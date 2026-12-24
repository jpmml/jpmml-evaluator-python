import threading

import jpype

from jpmml_evaluator import _classpath, JavaError, JNIBackend, PythonEvaluatorUtil

class JPypeBackend(JNIBackend):

	def __init__(self):
		super(JPypeBackend, self).__init__()
		JPypeBackend.ensureJVM()
		self.classLoader = jpype.JClass("java.lang.ClassLoader").getSystemClassLoader()
		self._ensureJavaClass(PythonEvaluatorUtil.JAVA_CLASS_NAME)

	@classmethod
	def _isJVMCreated(cls):
		return jpype.isJVMStarted()

	@classmethod
	def createJVM(cls, user_classpath = [], jvm_options = []):
		jpype.startJVM(*jvm_options, classpath = _classpath(user_classpath = user_classpath))
		# If the JVM was started by a non-main thread, then detach that thread,
		# so that the JVM can shut down in an orderly manner rather than hang indefinitely
		if threading.current_thread() is not threading.main_thread():
			jpype.JClass("java.lang.Thread").detach()

	@classmethod
	def destroyJVM(cls):
		jpype.shutdownJVM()

	def _loadJavaClass(self, className):
		return jpype.JClass(className, loader = self.classLoader)

	def forName(self, className):
		javaClass = self._ensureJavaClass(className)
		return javaClass.class_

	def newObject(self, className, *args):
		javaClass = self._ensureJavaClass(className)
		return javaClass(*args)

	def newArray(self, className, values):
		return list(values)

	def staticInvoke(self, className, methodName, *args):
		javaClass = self._ensureJavaClass(className)
		javaMember = getattr(javaClass, methodName)
		return javaMember(*args)

	def toJavaError(self, e):
		from jpype import JException
		if isinstance(e, JException):
			return JavaError(self, str(e.getClass().getName()), e.getMessage(), e.getStackTrace())
		return e
