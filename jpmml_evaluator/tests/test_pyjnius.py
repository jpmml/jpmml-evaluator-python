from unittest import TestCase

from jpmml_evaluator.pyjnius import PyJNIusBackend

from . import ConcurrencyTest, EvaluatorBuilderTest, EvaluatorTest, ForkTest, _JVM_OPTIONS

class PyJNIusConcurrencyTest(TestCase):

	def tearDown(self):
		PyJNIusBackend.destroyJVM()

	def test_concurrency(self):
		ConcurrencyTest().workflow("pyjnius")

class PyJNIusEvaluatorTest(TestCase):

	def setUp(self):
		PyJNIusBackend.createJVM(jvm_options = _JVM_OPTIONS)

	def tearDown(self):
		PyJNIusBackend.destroyJVM()

	def test_evaluatorBuilder(self):
		EvaluatorBuilderTest().workflow("pyjnius")

	def test_evaluator(self):
		EvaluatorTest().workflow("pyjnius", lax = True)

	def test_classLoading(self):
		EvaluatorTest().classLoadingWorkflow("pyjnius")

class PyJNIusForkTest(TestCase):

	def tearDown(self):
		PyJNIusBackend.destroyJVM()

	def test_fork(self):
		ForkTest().workflow("pyjnius", restartable = False)
