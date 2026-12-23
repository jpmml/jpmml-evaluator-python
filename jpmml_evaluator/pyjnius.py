from jpmml_evaluator import _classpath, JavaError, JNIBackend, PythonEvaluatorUtil

class PyJNIusBackend(JNIBackend):

	def __init__(self):
		super(PyJNIusBackend, self).__init__()
		PyJNIusBackend.ensureJVM()

	@classmethod
	def ensureJVM(cls):
		if not cls._isJVMCreated():
			cls.createJVM()
		from jnius import autoclass
		autoclass(PythonEvaluatorUtil.JAVA_CLASS_NAME)

	@classmethod
	def _isJVMCreated(cls):
		import jnius_config
		return jnius_config.classpath is not None

	@classmethod
	def createJVM(cls, user_classpath = [], jvm_options = []):
		import jnius_config

		jnius_config.add_options(*jvm_options)
		jnius_config.set_classpath(*_classpath(user_classpath = user_classpath))

	@classmethod
	def destroyJVM(cls):
		pass

	def loads(self, results):
		results = results.tostring()
		return super(PyJNIusBackend, self).loads(results)

	def _loadJavaClass(self, className):
		from jnius import autoclass
		return autoclass(className)

	def newObject(self, className, *args):
		javaClass = self._ensureJavaClass(className)
		return javaClass(*args)

	def newArray(self, className, values):
		return list(values)

	def staticInvoke(self, className, methodName, *args):
		if className == "java.lang.Class" and methodName == "forName":
			from jnius import find_javaclass
			return find_javaclass(*args)
		javaClass = self._ensureJavaClass(className)
		javaMember = javaClass.__dict__[methodName]
		return javaMember(*args)

	def toJavaError(self, e):
		from jnius import JavaException
		if isinstance(e, JavaException):
			return JavaError(self, e.classname, e.innermessage, e.stacktrace)
		return e
