from unittest import TestCase

from jpmml_evaluator.jpype import JPypeBackend

from . import EvaluatorTest, EvaluatorBuilderTest, _JVM_OPTIONS

class JPypeEvaluatorTest(TestCase):

	def setUp(self):
		JPypeBackend.createJVM(jvm_options = _JVM_OPTIONS)

	def tearDown(self):
		JPypeBackend.destroyJVM()

	def test_evaluatorBuilder(self):
		EvaluatorBuilderTest().workflow("jpype")

	def test_evaluator(self):
		EvaluatorTest().workflow("jpype", lax = False)
