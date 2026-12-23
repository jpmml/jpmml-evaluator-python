from unittest import TestCase

from jpmml_evaluator.py4j import Py4JBackend

from . import ConcurrencyTest, EvaluatorTest, EvaluatorBuilderTest, _JVM_OPTIONS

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
