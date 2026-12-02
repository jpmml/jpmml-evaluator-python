from unittest import TestCase

from jpmml_evaluator.py4j import Py4JBackend

from . import EvaluatorTest, EvaluatorBuilderTest, _JVM_OPTIONS

class Py4JEvaluatorTest(TestCase):

	def setUp(self):
		Py4JBackend.createGateway(jvm_options = _JVM_OPTIONS)

	def tearDown(self):
		Py4JBackend.destroyGateway()

	def test_evaluatorBuilder(self):
		EvaluatorBuilderTest().workflow("py4j")

	def test_evaluator(self):
		EvaluatorTest().workflow("py4j", lax = False)
