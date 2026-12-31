import gc
import os

from collections import namedtuple
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest import TestCase
from unittest.mock import patch

import numpy
import pandas

from jpmml_evaluator import make_backend, make_evaluator, Evaluator, JavaError, JNIBackend, PythonEvaluatorUtil

_JVM_OPTIONS = ["-Xmx256M"]

def _ensureBackend(backend):
	if isinstance(backend, str):
		backend = make_backend(backend)
	return backend

DataRecord = namedtuple("DataRecord", ["arguments", "label", "prediction"])

class ResourceMixin:

	@staticmethod
	def resourcePath(name):
		return os.path.join(os.path.dirname(__file__), "resources", name)

	@staticmethod
	def pmmlPath(algorithm, dataset):
		return ResourceMixin.resourcePath(algorithm + dataset + ".pmml")

	@staticmethod
	def csvInputPath(dataset):
		return ResourceMixin.resourcePath(dataset + ".csv")

	@staticmethod
	def csvOutputPath(algorithm, dataset):
		return ResourceMixin.resourcePath(algorithm + dataset + ".csv")

class DecisionTreeIris(ResourceMixin):

	ALGORITHM = "DecisionTree"

	DATASET = "Iris"

	PMML_PATH = ResourceMixin.pmmlPath(ALGORITHM, DATASET)

	CSV_INPUT_PATH = ResourceMixin.csvInputPath(DATASET)

	CSV_OUTPUT_PATH = ResourceMixin.csvOutputPath(ALGORITHM, DATASET)

	TARGET_NAME = "Species"

	DATA_RECORD = DataRecord(arguments = {"Sepal.Length" : 5.1, "Sepal.Width" : 3.5, "Petal.Length" : 1.4, "Petal.Width" : 0.2}, label = "setosa", prediction = "setosa")

class ConcurrencyTest(DecisionTreeIris, TestCase):

	def workflow(self, backend, n = 16):
		barrier = Barrier(n)

		def evaluate():
			barrier.wait()
			evaluator = make_evaluator(self.PMML_PATH, backend = backend)
			results = evaluator.evaluate(self.DATA_RECORD.arguments)
			return (evaluator.backend, results[self.TARGET_NAME])

		with ThreadPoolExecutor(max_workers = n) as executor:
			futures = [executor.submit(evaluate) for i in range(n)]
			backends, species = zip(*[future.result() for future in futures])

		self.assertEqual((self.DATA_RECORD.prediction, ) * n, species)

		return backends

class EvaluatorBuilderTest(DecisionTreeIris, TestCase):

	def workflow(self, backend):
		backend = _ensureBackend(backend)

		resource = self.PMML_PATH

		self.assertIsInstance(resource, str)

		evaluator = make_evaluator(resource, backend = backend)

		self.assertIsInstance(evaluator, Evaluator)
		self.assertEqual("Tree model", evaluator.getSummary())

		resource_path = Path(resource)

		self.assertIsInstance(resource_path, Path)

		evaluator = make_evaluator(resource_path, backend = backend)

		self.assertIsInstance(evaluator, Evaluator)

		with open(resource, "rb") as file:
			resource_bytes = bytes(file.read())

		self.assertIsInstance(resource_bytes, bytes)

		evaluator = make_evaluator(resource_bytes, backend = backend)

		self.assertIsInstance(evaluator, Evaluator)

		with self.assertRaises(JavaError):
			make_evaluator(Path(self.resourcePath("Missing.pmml")), backend = backend)

		with self.assertRaises(JavaError):
			make_evaluator(bytes("<X-Test/>", "utf-8"), backend = backend)

		with open(resource, "r") as file:
			resource_string = file.read()

		self.assertIsInstance(resource_string, str)

		evaluator = make_evaluator(resource_string, backend = backend)

		self.assertIsInstance(evaluator, Evaluator)

		with TemporaryDirectory() as tmp_dir:
			transpile_path = Path(tmp_dir) / (self.ALGORITHM + self.DATASET + ".jar")

			self.assertFalse(transpile_path.exists())

			evaluator = make_evaluator(resource_path, backend = backend, transpile = transpile_path)

			self.assertIsInstance(evaluator, Evaluator)
			self.assertTrue(transpile_path.is_file())

class EvaluatorTest(DecisionTreeIris, TestCase):

	def workflow(self, backend, lax):
		backend = _ensureBackend(backend)

		runtimeMXBean = backend.staticInvoke("java.lang.management.ManagementFactory", "getRuntimeMXBean")

		inputArguments = runtimeMXBean.getInputArguments()

		for jvm_option in _JVM_OPTIONS:
			self.assertTrue(inputArguments.contains(jvm_option))

		with self.assertRaises(Exception):
			backend.createJVM()

		pyArguments = {
			"missing" : None,
			"str" : str("one"),
			"int" : int(1),
			"float" : float(1.0),
			"bool" : bool(True)
		}
		pyResults = PythonEvaluatorUtil.evaluate(backend, None, pyArguments, True, None)

		self.assertDictEqual(pyArguments, pyResults)

		numpyArguments = {
			"int8" : numpy.int8(1),
			"int16" : numpy.int16(1),
			"int32" : numpy.int32(1),
			"float32" : numpy.float32(1.0),
			"float64" : numpy.float64(1.0)
		}
		numpyResults = PythonEvaluatorUtil.evaluate(backend, None, numpyArguments, True, None)

		self.assertDictEqual({"int8" : 1, "int16" : 1, "int32" : 1, "float32" : float(1.0), "float64" : float(1.0)}, numpyResults)

		pyArguments_dict = {
			"columns" : ["missing", "str", "int", "float", "bool"],
			"data" : [[None, None], [str("one"), str("two")], [int(1), int(2)], [float(1.0), float(2.0)], [bool(True), bool(False)]]
		}
		pyResults_dict = PythonEvaluatorUtil.evaluateAll(backend, None, pyArguments_dict, True, None, 1)

		self.assertEqual(pyArguments_dict["columns"], pyResults_dict["columns"])
		self.assertEqual(pyArguments_dict["data"], pyResults_dict["data"])
		self.assertIsNone(pyResults_dict["errors"])

		pyArguments_dict = {
			"columns" : ["int"],
			"data" : [list(range(2500))]
		}
		pyResults_dict = PythonEvaluatorUtil.evaluateAll(backend, None, pyArguments_dict, True, None, 1)

		self.assertEqual(pyArguments_dict["data"], pyResults_dict["data"])

		nanArguments = {
			"float" : float("NaN"),
			"float32" : numpy.float32("NaN"),
			"float64" : numpy.float64("NaN")
		}
		nanResults = PythonEvaluatorUtil.evaluate(backend, None, nanArguments, True, None)

		self.assertDictEqual({"float" : None, "float32" : None, "float64" : None}, nanResults)

		nanResults = PythonEvaluatorUtil.evaluate(backend, None, nanArguments, False, None)

		self.assertEqual(3, len(nanResults))
		self.assertTrue(all(numpy.isnan(value) for value in nanResults.values()))

		nanArguments_dict = {
			"columns" : ["float"],
			"data" : [[float(1.0), float("NaN"), None]]
		}
		nanResults_dict = PythonEvaluatorUtil.evaluateAll(backend, None, nanArguments_dict, True, None, 1)

		self.assertEqual(["float"], nanResults_dict["columns"])
		self.assertEqual([[float(1.0), None, None]], nanResults_dict["data"])

		nanResults_dict = PythonEvaluatorUtil.evaluateAll(backend, None, nanArguments_dict, False, None, 1)

		self.assertEqual(float(1.0), nanResults_dict["data"][0][0])
		self.assertTrue(numpy.isnan(nanResults_dict["data"][0][1]))
		self.assertEqual(None, nanResults_dict["data"][0][2])

		with make_evaluator(self.PMML_PATH, backend = backend, lax = lax, reporting = True, transpile = True) as evaluator:
			self.assertFalse(evaluator.isClosed())

			self.checkEvaluator(evaluator)

			unloadedClassCountBeforeClose = self.getUnloadedClassCount(backend)

		unloadedClassCountAfterClose = self.getUnloadedClassCount(backend)

		self.assertTrue(unloadedClassCountAfterClose > unloadedClassCountBeforeClose)

		self.assertTrue(evaluator.isClosed())
		self.assertFalse(hasattr(evaluator, "inputFields"))
		self.assertFalse(hasattr(evaluator, "targetFields"))
		self.assertFalse(hasattr(evaluator, "outputFields"))
		self.assertFalse(hasattr(evaluator, "dropColumns"))

		with self.assertRaises(RuntimeError):
			evaluator.verify()

		with self.assertRaises(RuntimeError):
			evaluator.getInputFields()

		with self.assertRaises(RuntimeError):
			evaluator.evaluate({})

		with self.assertRaises(RuntimeError):
			evaluator.evaluateAll(pandas.DataFrame())

		evaluator.close()

		self.assertTrue(evaluator.isClosed())

	def classLoadingWorkflow(self, backend):
		backend = _ensureBackend(backend)

		with open(self.PMML_PATH, "rb") as file:
			pmml = file.read()

		arguments = self.DATA_RECORD.arguments

		with TemporaryDirectory() as tmp_dir:
			transpile_path = Path(tmp_dir) / (self.ALGORITHM + self.DATASET + ".jar")

			with make_evaluator(pmml, backend = backend, reporting = True, transpile = True) as parent:
				self.assertEqual(self.DATA_RECORD.prediction, parent.evaluate(arguments)[self.TARGET_NAME])

				with make_evaluator(pmml.replace(b"setosa", b"Setosa"), backend = backend, transpile = transpile_path) as child:
					self.assertEqual("Setosa", child.evaluate(arguments)[self.TARGET_NAME])
					self.assertEqual(self.DATA_RECORD.prediction, parent.evaluate(arguments)[self.TARGET_NAME])

					unloadedClassCountBeforeChildClose = self.getUnloadedClassCount(backend)

				unloadedClassCountAfterChildClose = self.getUnloadedClassCount(backend)

				self.assertTrue(unloadedClassCountAfterChildClose > unloadedClassCountBeforeChildClose)

				self.checkEvaluator(parent)

				unloadedClassCountBeforeParentClose = self.getUnloadedClassCount(backend)

			unloadedClassCountAfterParentClose = self.getUnloadedClassCount(backend)

			self.assertTrue(unloadedClassCountAfterParentClose > unloadedClassCountBeforeParentClose)

	def checkEvaluator(self, evaluator):
		import polars

		self.assertEqual("Java", evaluator.getSummary())

		evaluator.verify()

		self.assertEqual(2, len(evaluator.getInputFields()))
		self.assertEqual(1, len(evaluator.getTargetFields()))
		self.assertEqual(5, len(evaluator.getOutputFields()))

		targetField = evaluator.getTargetFields()[0]

		probabilityOutputFields = evaluator.getOutputFields()[0:3]
		reportOutputField = evaluator.getOutputFields()[-1]

		self.assertEqual(self.TARGET_NAME, targetField.getName())
		self.assertEqual("string", targetField.getDataType())
		self.assertEqual("categorical", targetField.getOpType())

		arguments = {
			"Sepal.Length" : "error",
			"Sepal.Width" : "error",
			"Petal.Length" : "error",
			"Petal.Width" : "error"
		}
		print(arguments)

		try:
			results = evaluator.evaluate(arguments)

			self.fail()
		except JavaError as je:
			self.assertIsNotNone(je.className)
			self.assertIsNotNone(je.message)
			self.assertTrue(len(je.stackTraceElements) > 0)
			self.assertFalse(je.isInstance("java.lang.String"))
			self.assertTrue(je.isInstance("org.jpmml.evaluator.ValueCheckException"))
			self.assertTrue(je.isInstance("org.jpmml.evaluator.EvaluationException"))
			self.assertFalse(je.isInstance("org.jpmml.model.InvalidMarkupException"))
			self.assertFalse(je.isInstance("org.jpmml.model.UnsupportedMarkupException"))
			self.assertTrue(je.isInstance("org.jpmml.model.PMMLException"))
			self.assertTrue(je.isInstance("java.lang.RuntimeException"))

		arguments = self.DATA_RECORD.arguments
		print(arguments)

		results = evaluator.evaluate(arguments)
		print(results)

		self.assertEqual(6, len(results))

		self.assertEqual(self.DATA_RECORD.prediction, results[self.TARGET_NAME])
		self.assertEqual(1.0, results["probability(setosa)"])
		self.assertEqual(0.0, results["probability(versicolor)"])
		self.assertEqual(0.0, results["probability(virginica)"])
		self.assertEqual(1, results["nodeId"])
		self.assertTrue(results["report(probability(versicolor))"].startswith("<math "))

		evaluator.suppressResultFields([targetField])
		self.assertTrue(hasattr(evaluator, "dropColumns"))

		results = evaluator.evaluate(arguments)

		self.assertEqual(5, len(results))

		evaluator.suppressResultFields([])
		self.assertFalse(hasattr(evaluator, "dropColumns"))

		arguments_df = pandas.read_csv(self.CSV_INPUT_PATH, sep = ",")
		print(arguments_df.head(5))

		results_df = evaluator.evaluateAll(arguments_df, parallelism = 1)
		#print(results_df.head(5))

		self.assertEqual((150, 6), results_df.shape)
		self.assertEqual(arguments_df.index.tolist(), results_df.index.tolist())
		self.assertIsNot(arguments_df.index, results_df.index)

		arguments_df = arguments_df.set_index(("row_{}".format(row + 1) for row in arguments_df.index.tolist()))

		evaluator.suppressResultFields([reportOutputField])

		error_arguments_df = arguments_df.astype(object)
		error_arguments_df.iloc[13, :] = "error"

		self.checkEvaluateAll(evaluator, arguments_df, error_arguments_df)

		missing_arguments_df = arguments_df.astype(str)
		missing_arguments_df.loc[missing_arguments_df.index[0], "Petal.Length"] = None

		results_df = evaluator.evaluateAll(missing_arguments_df, nan_as_missing = True)
		nan_results_df = evaluator.evaluateAll(missing_arguments_df, nan_as_missing = False)

		self.assertEqual(results_df.columns.tolist(), nan_results_df.columns.tolist())
		self.assertEqual(results_df[self.TARGET_NAME].to_list(), nan_results_df[self.TARGET_NAME].to_list())
		if "errors" in results_df.columns:
			self.assertEqual(results_df["errors"].to_list(), nan_results_df["errors"].to_list())

		arguments_df = polars.read_csv(self.CSV_INPUT_PATH, separator = ",")

		error_arguments_df = arguments_df.cast(polars.String)
		for column in error_arguments_df.columns:
			error_arguments_df[13, column] = "error"

		self.checkEvaluateAll(evaluator, arguments_df, error_arguments_df)

		evaluator.suppressResultFields(None)

		evaluator.suppressResultFields([targetField])

	def checkEvaluateAll(self, evaluator, arguments_df, error_arguments_df):
		expected_results_df = pandas.read_csv(self.CSV_OUTPUT_PATH, sep = ",")

		targetFieldName = evaluator.getTargetFields()[0].getName()
		probabilityOutputFieldNames = [probabilityOutputField.getName() for probabilityOutputField in evaluator.getOutputFields()[0:3]]

		errorMessage = "org.jpmml.evaluator.ValueCheckException: Field \"Petal.Length\" cannot accept invalid value \"error\""

		results_df, errors = evaluator.evaluateAll(arguments_df, error_col = None, parallelism = 3)

		self.assertIsInstance(results_df, type(arguments_df))
		self.assertEqual((150, 5), results_df.shape)
		self.checkIndex(arguments_df, results_df)

		self.assertEqual(expected_results_df.columns.tolist(), list(results_df.columns))
		self.assertEqual(expected_results_df[targetFieldName].to_list(), results_df[targetFieldName].to_list())
		self.assertTrue(numpy.allclose(expected_results_df[probabilityOutputFieldNames].to_numpy(), results_df[probabilityOutputFieldNames].to_numpy(), rtol = 1e-13, atol = 1e-13))
		self.assertEqual(expected_results_df["nodeId"].to_list(), results_df["nodeId"].to_list())

		self.assertIsNone(errors)

		results_df = evaluator.evaluateAll(error_arguments_df)

		self.assertIsInstance(results_df, type(arguments_df))
		self.assertEqual((150, 6), results_df.shape)
		self.checkIndex(error_arguments_df, results_df)

		self.assertEqual(1, sum(value is not None for value in results_df["errors"].to_list()))
		self.assertIsNone(results_df[self.TARGET_NAME].to_list()[13])
		self.assertEqual(errorMessage, results_df["errors"].to_list()[13])

		results_df, errors = evaluator.evaluateAll(error_arguments_df, error_col = None)

		self.assertEqual((150, 5), results_df.shape)
		self.checkIndex(error_arguments_df, results_df)

		self.assertIsNone(results_df[self.TARGET_NAME].to_list()[13])

		self.assertEqual((150,), errors.shape)
		self.checkIndex(error_arguments_df, errors)

		self.assertEqual(1, sum(value is not None for value in errors.to_list()))
		self.assertEqual(errorMessage, errors.to_list()[13])

	def checkIndex(self, arguments_df, results):
		import polars

		if isinstance(results, (pandas.DataFrame, pandas.Series)):
			self.assertEqual(arguments_df.index.tolist(), results.index.tolist())
			self.assertIsNot(arguments_df.index, results.index)
		elif isinstance(results, (polars.DataFrame, polars.Series)):
			pass
		else:
			raise TypeError()

	def getUnloadedClassCount(self, backend):
		gc.collect()
		backend.staticInvoke("java.lang.System", "gc")
		classLoadingMXBean = backend.staticInvoke("java.lang.management.ManagementFactory", "getClassLoadingMXBean")
		return classLoadingMXBean.getUnloadedClassCount()

class ForkTest(DecisionTreeIris, TestCase):

	def workflow(self, backend, restartable):
		arguments = self.DATA_RECORD.arguments

		evaluator = make_evaluator(self.PMML_PATH, backend = backend)
		self.assertEqual(self.DATA_RECORD.prediction, evaluator.evaluate(arguments)[self.TARGET_NAME])

		def evaluate(get_evaluator):
			try:
				return get_evaluator().evaluate(arguments)[self.TARGET_NAME]
			except Exception as e:
				return type(e).__name__

		def child(put):
			put(evaluate(lambda: evaluator))
			put(evaluate(lambda: make_evaluator(self.PMML_PATH, backend = backend)))

		if isinstance(evaluator.backend, JNIBackend):
			results = []

			with patch("os.getpid", return_value = os.getpid() + 1):
				child(results.append)
		else:
			context = get_context("fork")
			queue = context.Queue()

			process = context.Process(target = child, args = (queue.put,))
			process.start()
			process.join(timeout = 60)

			if process.is_alive():
				process.kill()
				self.fail("The forked child process did not terminate")

			results = [queue.get(timeout = 10), queue.get(timeout = 10)]

		self.assertEqual(["RuntimeError", self.DATA_RECORD.prediction if restartable else "RuntimeError"], results)
