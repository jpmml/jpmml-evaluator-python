import os
import pickle
import sys

from abc import abstractmethod, abstractclassmethod, ABC
from pandas import DataFrame, Series, StringDtype
from pathlib import Path
from threading import RLock

from .metadata import __copyright__, __license__, __version__

class PythonEvaluatorUtil:
	JAVA_CLASS_NAME = "org.jpmml.evaluator.python.PythonEvaluatorUtil"

	def __init__(self):
		raise RuntimeError()

	@staticmethod
	def evaluate(backend, javaEvaluator, arguments, nanAsMissing, dropColumns):
		arguments = backend.dumps(arguments)
		try:
			results = backend.staticInvoke(PythonEvaluatorUtil.JAVA_CLASS_NAME, "evaluate", javaEvaluator, arguments, nanAsMissing, dropColumns)
		except Exception as e:
			raise backend.toJavaError(e)
		results = backend.loads(results)
		return results

	@staticmethod
	def evaluateAll(backend, javaEvaluator, arguments_dict, nanAsMissing, dropColumns, parallelism):
		arguments_dict = backend.dumps(arguments_dict)
		try:
			results_dict = backend.staticInvoke(PythonEvaluatorUtil.JAVA_CLASS_NAME, "evaluateAll", javaEvaluator, arguments_dict, nanAsMissing, dropColumns, parallelism)
		except Exception as e:
			raise backend.toJavaError(e)
		results_dict = backend.loads(results_dict)
		return results_dict

class JavaBackend(ABC):

	_lock = RLock()

	def __init__(self):
		self.javaClasses_ = {}

	def dumps(self, arguments):
		return pickle.dumps(arguments, protocol = 2)

	def loads(self, results):
		return pickle.loads(results)

	@classmethod
	def ensureJVM(cls):
		with JavaBackend._lock:
			if not cls._isJVMCreated():
				cls.createJVM()

	@abstractclassmethod
	def _isJVMCreated(cls):
		raise NotImplementedError()

	@abstractclassmethod
	def createJVM(cls, user_classpath = [], jvm_options = []):
		raise NotImplementedError()

	@abstractclassmethod
	def destroyJVM(cls):
		raise NotImplementedError()

	def _checkPid(self, pid):
		childPid = os.getpid()
		if pid != childPid:
			raise RuntimeError("The forked child process {1} cannot use a JVM that was started in the parent process {0}. Start the JVM after forking, or use the 'spawn' multiprocessing start method".format(pid, childPid))

	def _ensureJavaClass(self, className):
		try:
			return self.javaClasses_[className]
		except KeyError:
			javaClass = self._loadJavaClass(className)
			self.javaClasses_[className] = javaClass
			return javaClass

	@abstractmethod
	def _loadJavaClass(self, className):
		raise NotImplementedError()

	@abstractmethod
	def forName(self, className):
		raise NotImplementedError()

	@abstractmethod
	def newArray(self, className, values):
		raise NotImplementedError()

	@abstractmethod
	def newObject(self, className, *args):
		raise NotImplementedError()

	@abstractmethod
	def staticInvoke(self, className, methodName, *args):
		raise NotImplementedError()

	@abstractmethod
	def toJavaError(self, e):
		return e

class JNIBackend(JavaBackend):

	_jvmPid = None

	def __init__(self):
		super(JNIBackend, self).__init__()

	def _ensureJavaClass(self, className):
		if JNIBackend._jvmPid is None:
			JNIBackend._jvmPid = os.getpid()
		else:
			self._checkPid(JNIBackend._jvmPid)
		return super(JNIBackend, self)._ensureJavaClass(className)

class JavaObject(object):

	def __init__(self, backend):
		if not isinstance(backend, JavaBackend):
			raise TypeError("The backend object (Python class {0}) is not a {1}".format(_fqn(backend), JavaBackend.__name__))
		self.backend = backend

class JavaError(JavaObject, Exception):

	def __init__(self, backend, className, message, stackTraceElements):
		super(JavaError, self).__init__(backend)
		self.className = className
		self.message = message
		self.stackTraceElements = stackTraceElements

	def __str__(self):
		return "{0}: {1}".format(self.className, self.message)

	def isInstance(self, className):
		clazz = self.backend.forName(className)
		selfClazz = self.backend.forName(self.className)
		return clazz.isAssignableFrom(selfClazz)

class ModelField(JavaObject):

	def __init__(self, backend, javaModelField):
		super(ModelField, self).__init__(backend)
		self.javaModelField = javaModelField
		# Transform Java objects to Python strings
		self.name = str(javaModelField.getName())
		self.dataType = str(javaModelField.getDataType().value())
		self.opType = str(javaModelField.getOpType().value())

	def __str__(self):
		return self.javaModelField.toString()

	def getName(self):
		return self.name

	def getDataType(self):
		return self.dataType

	def getOpType(self):
		return self.opType

def _initModelFields(backend, javaModelFields):
	return [ModelField(backend, javaModelFields.get(i)) for i in range(javaModelFields.size())]

class Evaluator(JavaObject):

	JAVA_INVOKER_CLASS_NAME = "org.jpmml.evaluator.python.PythonEvaluatorInvoker"

	def __init__(self, backend, javaEvaluator):
		super(Evaluator, self).__init__(backend)
		self.javaEvaluator = javaEvaluator

	def _requireJavaEvaluator(self):
		if self.isClosed():
			raise RuntimeError("The Evaluator object has been closed")
		return self.javaEvaluator

	def _invokeJavaEvaluator(self, methodName, *args):
		return self.backend.staticInvoke(Evaluator.JAVA_INVOKER_CLASS_NAME, methodName, self._requireJavaEvaluator(), *args)

	def getSummary(self):
		return str(self._invokeJavaEvaluator("getSummary"))

	def verify(self):
		try:
			self._invokeJavaEvaluator("verify")
		except Exception as e:
			raise self.backend.toJavaError(e)
		return self

	def getInputFields(self):
		if not hasattr(self, "inputFields"):
			self.inputFields = _initModelFields(self.backend, self._invokeJavaEvaluator("getInputFields"))
		return self.inputFields

	def getTargetFields(self):
		if not hasattr(self, "targetFields"):
			self.targetFields = _initModelFields(self.backend, self._invokeJavaEvaluator("getTargetFields"))
		return self.targetFields

	def getOutputFields(self):
		if not hasattr(self, "outputFields"):
			self.outputFields = _initModelFields(self.backend, self._invokeJavaEvaluator("getOutputFields"))
		return self.outputFields

	def evaluate(self, arguments, nan_as_missing = True):
		results = PythonEvaluatorUtil.evaluate(self.backend, self._requireJavaEvaluator(), arguments, nan_as_missing, self.dropColumns if hasattr(self, "dropColumns") else None)
		return results

	def evaluateAll(self, arguments_df, nan_as_missing = True, error_col = "errors", parallelism = -1):
		javaEvaluator = self._requireJavaEvaluator()
		polars = sys.modules.get("polars")
		if isinstance(arguments_df, DataFrame):
			columns = arguments_df.columns.tolist()
			data = []
			for column in columns:
				values = arguments_df[column]
				if isinstance(values.dtype, StringDtype):
					values = values.to_numpy(dtype = object, na_value = None)
				data.append(values.tolist())
		elif (polars is not None) and isinstance(arguments_df, polars.DataFrame):
			columns = arguments_df.columns
			data = []
			for column in columns:
				data.append(arguments_df.get_column(column).to_list())
		else:
			raise TypeError("The arguments object (Python class {0}) is not a Pandas or Polars DataFrame".format(_fqn(arguments_df)))
		arguments_dict = {
			"columns" : columns,
			"data" : data
		}
		results_dict = PythonEvaluatorUtil.evaluateAll(self.backend, javaEvaluator, arguments_dict, nan_as_missing, self.dropColumns if hasattr(self, "dropColumns") else None, parallelism)
		columns = results_dict["columns"]
		data = results_dict["data"]
		errors = results_dict["errors"]
		if isinstance(arguments_df, DataFrame):
			results_df = DataFrame()
			for idx, column in enumerate(columns):
				values = Series(data[idx])
				if isinstance(values.dtype, StringDtype):
					values = Series(data[idx], dtype = object)
				results_df[column] = values
			if len(arguments_df) == len(results_df):
				results_df.index = arguments_df.index.copy()
			if errors is not None:
				errors = Series(errors, name = error_col, dtype = object)
				if len(arguments_df) == len(errors):
					errors.index = arguments_df.index.copy()
			if error_col:
				if errors is not None:
					results_df[error_col] = errors
		elif (polars is not None) and isinstance(arguments_df, polars.DataFrame):
			results_df = polars.DataFrame({column : data[idx] for idx, column in enumerate(columns)})
			if errors is not None:
				errors = polars.Series(error_col, errors, dtype = polars.String)
			if error_col:
				if errors is not None:
					results_df = results_df.with_columns(errors)
		else:
			raise TypeError("The arguments object (Python class {0}) is not a Pandas or Polars DataFrame".format(_fqn(arguments_df)))
		if error_col:
			return results_df
		else:
			return (results_df, errors)

	def predict(self, X):
		return self.evaluateAll(X)

	def suppressResultFields(self, resultFields):
		if resultFields:
			self.dropColumns = self.backend.newArray("java.lang.String", [resultField.getName() for resultField in resultFields])
		else:
			if hasattr(self, "dropColumns"):
				del self.dropColumns

	def isClosed(self):
		return self.javaEvaluator is None

	def close(self):
		self.javaEvaluator = None
		if hasattr(self, "inputFields"):
			del self.inputFields
		if hasattr(self, "targetFields"):
			del self.targetFields
		if hasattr(self, "outputFields"):
			del self.outputFields
		if hasattr(self, "dropColumns"):
			del self.dropColumns

	def __enter__(self):
		return self

	def __exit__(self, exc_type, exc_value, traceback):
		self.close()

class ModelEvaluatorBuilder(JavaObject):

	JAVA_INVOKER_CLASS_NAME = "org.jpmml.evaluator.python.PythonModelEvaluatorBuilderInvoker"

	def __init__(self, backend, javaPMML, lax = False):
		super(ModelEvaluatorBuilder, self).__init__(backend)
		self.javaModelEvaluatorBuilder = backend.newObject("org.jpmml.evaluator.ModelEvaluatorBuilder", javaPMML)
		self.setCheckSchema(not lax)

	def _invokeJavaModelEvaluatorBuilder(self, methodName, *args):
		return self.backend.staticInvoke(type(self).JAVA_INVOKER_CLASS_NAME, methodName, self.javaModelEvaluatorBuilder, *args)

	def setReportingValueFactoryFactory(self):
		javaValueFactoryFactory = self.backend.staticInvoke("org.jpmml.evaluator.reporting.ReportingValueFactoryFactory", "newInstance")
		self._invokeJavaModelEvaluatorBuilder("setValueFactoryFactory", javaValueFactoryFactory)
		return self

	def getCheckSchema(self):
		return bool(self._invokeJavaModelEvaluatorBuilder("getCheckSchema"))

	def setCheckSchema(self, checkSchema = True):
		self._invokeJavaModelEvaluatorBuilder("setCheckSchema", checkSchema)
		return self

	def build(self):
		try:
			javaEvaluator = self._invokeJavaModelEvaluatorBuilder("build")
		except Exception as e:
			raise self.backend.toJavaError(e)
		return Evaluator(self.backend, javaEvaluator)

class LoadingModelEvaluatorBuilder(ModelEvaluatorBuilder):

	JAVA_INVOKER_CLASS_NAME = "org.jpmml.evaluator.python.PythonLoadingModelEvaluatorBuilderInvoker"

	def __init__(self, backend, lax = False):
		super(ModelEvaluatorBuilder, self).__init__(backend)
		self.javaModelEvaluatorBuilder = backend.newObject("org.jpmml.evaluator.LoadingModelEvaluatorBuilder")
		self.setCheckSchema(not lax)

	def getLocatable(self):
		return bool(self._invokeJavaModelEvaluatorBuilder("getLocatable"))

	def setLocatable(self, locatable = False):
		self._invokeJavaModelEvaluatorBuilder("setLocatable", locatable)
		return self

	def getMutable(self):
		return bool(self._invokeJavaModelEvaluatorBuilder("getMutable"))

	def setMutable(self, mutable = False):
		self._invokeJavaModelEvaluatorBuilder("setMutable", mutable)
		return self

	def loadFile(self, path):
		if isinstance(path, os.PathLike):
			path = os.fspath(path)
		javaFile = self.backend.newObject("java.io.File", path)
		try:
			self._invokeJavaModelEvaluatorBuilder("load", javaFile)
		except Exception as e:
			raise self.backend.toJavaError(e)
		return self

	def loadString(self, string):
		return self.loadBytes(bytes(string, "utf-8"))

	def loadBytes(self, bytes):
		javaInputStream = self.backend.newObject("java.io.ByteArrayInputStream", bytes)
		try:
			self._invokeJavaModelEvaluatorBuilder("load", javaInputStream)
		except Exception as e:
			raise self.backend.toJavaError(e)
		javaInputStream.close()
		return self

	def transform(self, javaPMMLTransformer):
		try:
			self._invokeJavaModelEvaluatorBuilder("transform", javaPMMLTransformer)
		except Exception as e:
			raise self.backend.toJavaError(e)
		return self

	def transpile(self, path = None):
		""" Translates and compiles the PMML class model object to Java bytecode.

		The PMML object must have been loaded as mutable.
		To ensure mutability, call setMutable(True) before loading.
		"""
		if not self.getMutable():
			raise RuntimeError("The PMML object is not mutable. Call setMutable(True) and re-load")
		if isinstance(path, os.PathLike):
			path = os.fspath(path)
		if path:
			javaFile = self.backend.newObject("java.io.File", path)
			javaTranspiler = self.backend.newObject("org.jpmml.transpiler.FileTranspiler", None, javaFile)
		else:
			javaTranspiler = self.backend.newObject("org.jpmml.transpiler.InMemoryTranspiler", None)
		javaTranspilerTransformer = self.backend.newObject("org.jpmml.transpiler.TranspilerTransformer", javaTranspiler)
		return self.transform(javaTranspilerTransformer)

def make_backend(alias):
	if not isinstance(alias, str):
		raise TypeError("The backend alias (Python class {0}) is not a string".format(_fqn(alias)))
	if alias.lower() == "jpype":
		from jpmml_evaluator.jpype import JPypeBackend
		return JPypeBackend()
	elif alias.lower() == "pyjnius":
		from jpmml_evaluator.pyjnius import PyJNIusBackend
		return PyJNIusBackend()
	elif alias.lower() == "py4j":
		from jpmml_evaluator.py4j import Py4JBackend
		return Py4JBackend()
	else:
		aliases = ["jpype", "pyjnius", "py4j"]
		raise ValueError("The backend alias {0!r} is not in {1}".format(alias, aliases))

def make_evaluator(obj, backend = "jpype", lax = False, locatable = False, reporting = False, transpile = False):
	""" Builds an Evaluator based on a PMML file.

	Parameters:
	----------
	obj: Path-like, string or bytes
		Loads the model from PMML XML.
		If Path-like, loads it from the corresponding file in local filesystem.
		If string or bytes, parses it as-is.

	backend: JavaBackend or string
		The Java backend or its alias

	lax: boolean
		If True, skip model schema sanity checks.

	locatable: boolean
		If True, retain SAX Locator information (if available),
		which leads to more informative exception messages.

	reporting: boolean
		If True, activate the reporting Value API.

	transpile: Path-like or boolean
		Performs transpilation.
		If Path-like, writes the JAR file to the corresponding file in local filesystem.
		If True, keeps the JAR file in memory.
	"""

	if isinstance(backend, JavaBackend):
		pass
	elif isinstance(backend, str):
		backend = make_backend(backend)
	else:
		raise TypeError("The backend object (Python class {0}) is not a {1} or a backend alias string".format(_fqn(backend), JavaBackend.__name__))

	evaluatorBuilder = LoadingModelEvaluatorBuilder(backend, lax) \
		.setLocatable(locatable) \
		.setMutable(bool(transpile))

	if isinstance(obj, os.PathLike):
		evaluatorBuilder = evaluatorBuilder.loadFile(obj)
	elif isinstance(obj, str):
		if len(obj) < 1024 and os.path.isfile(obj):
			evaluatorBuilder = evaluatorBuilder.loadFile(obj)
		else:
			evaluatorBuilder = evaluatorBuilder.loadString(obj)
	elif isinstance(obj, bytes):
		evaluatorBuilder = evaluatorBuilder.loadBytes(obj)
	else:
		raise TypeError("The PMML XML source object (Python class {0}) is not a Path-like object, a string or a bytes object".format(_fqn(obj)))

	if reporting:
		evaluatorBuilder = evaluatorBuilder.setReportingValueFactoryFactory()

	if transpile:
		evaluatorBuilder = evaluatorBuilder.transpile(transpile if isinstance(transpile, (str, os.PathLike)) else None)

	return evaluatorBuilder.build()

def _fqn(obj):
	clazz = type(obj)
	return ".".join([clazz.__module__, clazz.__name__])

def _package_data_jars(data_dir):
	package_dir = Path(__import__("jpmml_evaluator").__file__).parent
	package_data_dir = package_dir / data_dir

	jars = []
	resources = package_data_dir.iterdir()
	for resource in resources:
		resource = resource.resolve()
		if resource.suffix == ".jar":
			jars.append(str(resource))
	return jars

def _classpath(user_classpath):
	return _package_classpath() + [os.fspath(user_jar) for user_jar in user_classpath]

def _package_classpath():
	return _package_data_jars("resources") + _package_data_jars("dependencies")
