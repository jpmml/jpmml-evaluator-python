from threading import Thread
from unittest import TestCase

from jpmml_evaluator.jpype import JPypeBackend

from . import ConcurrencyTest, EvaluatorBuilderTest, EvaluatorTest, ForkTest, _JVM_OPTIONS

class JPypeConcurrencyTest(TestCase):

	def tearDown(self):
		JPypeBackend.destroyJVM()

	def test_concurrency(self):
		ConcurrencyTest().workflow("jpype")

class JPypeEvaluatorTest(TestCase):

	def setUp(self):
		JPypeBackend.createJVM(jvm_options = _JVM_OPTIONS)

	def tearDown(self):
		JPypeBackend.destroyJVM()

	def test_evaluatorBuilder(self):
		EvaluatorBuilderTest().workflow("jpype")

	def test_evaluator(self):
		EvaluatorTest().workflow("jpype", lax = False)

	def test_classLoading(self):
		EvaluatorTest().classLoadingWorkflow("jpype")

class JPypeForkTest(TestCase):

	def tearDown(self):
		JPypeBackend.destroyJVM()

	def test_fork(self):
		ForkTest().workflow("jpype", restartable = False)

class JPypeNonMainThreadTest(TestCase):

	def tearDown(self):
		JPypeBackend.destroyJVM()

	def test_nonMainThread(self):
		thread = Thread(target = JPypeBackend)
		thread.start()
		thread.join()

		backend = JPypeBackend()
		self.assertEqual("HELLO WORLD", backend.newObject("java.lang.String", "Hello World").toUpperCase())
