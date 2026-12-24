import os

from unittest import skipUnless, TestCase

from jpmml_evaluator.py4j import Py4JBackend

from . import ConcurrencyTest, EvaluatorBuilderTest, EvaluatorTest, ForkTest, _JVM_OPTIONS

class Py4JConcurrencyTest(TestCase):

	def tearDown(self):
		Py4JBackend.destroyJVM()

	def test_concurrency(self):
		backends = ConcurrencyTest().workflow("py4j")
		self.assertEqual(1, len(set(id(backend.gateway) for backend in backends)))

class Py4JEvaluatorTest(TestCase):

	def setUp(self):
		Py4JBackend.createJVM(jvm_options = _JVM_OPTIONS)

	def tearDown(self):
		Py4JBackend.destroyJVM()

	def test_evaluatorBuilder(self):
		EvaluatorBuilderTest().workflow("py4j")

	def test_evaluator(self):
		EvaluatorTest().workflow("py4j", lax = False)

	def test_classLoading(self):
		EvaluatorTest().classLoadingWorkflow("py4j")

@skipUnless(hasattr(os, "fork"), "Requires os.fork()")
class Py4JForkTest(TestCase):

	def tearDown(self):
		Py4JBackend.destroyJVM()

	def test_fork(self):
		ForkTest().workflow("py4j", restartable = True)
