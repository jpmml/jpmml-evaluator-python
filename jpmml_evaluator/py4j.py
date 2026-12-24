from __future__ import absolute_import

import os

from py4j.java_gateway import JavaGateway
from py4j.protocol import Py4JJavaError

from jpmml_evaluator import _classpath, JavaBackend, JavaError, PythonEvaluatorUtil

class Py4JBackend(JavaBackend):

	gateway = None

	_gatewayOwnerPid = None

	def __init__(self, gateway = None):
		super(Py4JBackend, self).__init__()
		if not gateway:
			gateway = Py4JBackend.ensureGateway()
		self.gateway = gateway
		self.gatewayClientPid = os.getpid()
		self._ensureJavaClass(PythonEvaluatorUtil.JAVA_CLASS_NAME)

	@classmethod
	def ensureGateway(cls):
		cls.ensureJVM()
		return cls.gateway

	@classmethod
	def createGateway(cls, user_classpath = [], jvm_options = []):
		if cls._isJVMCreated():
			raise RuntimeError("Gateway is already running")
		cls.gateway = JavaGateway.launch_gateway(classpath = os.pathsep.join(_classpath(user_classpath = user_classpath)), javaopts = jvm_options, die_on_exit = True, enable_auth = True)
		cls._gatewayOwnerPid = os.getpid()

	@classmethod
	def destroyGateway(cls):
		if cls._isJVMCreated():
			cls.gateway.shutdown()
		cls.gateway = None
		cls._gatewayOwnerPid = None

	@classmethod
	def _isJVMCreated(cls):
		return (cls.gateway is not None) and (cls._gatewayOwnerPid == os.getpid())

	@classmethod
	def createJVM(cls, user_classpath = [], jvm_options = []):
		cls.createGateway(user_classpath = user_classpath, jvm_options = jvm_options)

	@classmethod
	def destroyJVM(cls):
		cls.destroyGateway()

	def _ensureJavaClass(self, className):
		pid = os.getpid()
		if self.gatewayClientPid != pid:
			raise RuntimeError("The forked child process {1} cannot use a JVM that was started in the parent process {0}. Start the JVM after forking, or use the 'spawn' multiprocessing start method".format(self.gatewayClientPid, pid))
		return super(Py4JBackend, self)._ensureJavaClass(className)

	def _loadJavaClass(self, className):
		return getattr(self.gateway.jvm, className)

	def newObject(self, className, *args):
		javaClass = self._ensureJavaClass(className)
		return javaClass(*args)

	def newArray(self, className, values):
		javaClass = self._ensureJavaClass(className)
		javaArray = self.gateway.new_array(javaClass, len(values))
		for idx, value in enumerate(values):
			javaArray[idx] = value
		return javaArray

	def staticInvoke(self, className, methodName, *args):
		javaClass = self._ensureJavaClass(className)
		javaMember = getattr(javaClass, methodName)
		return javaMember(*args)

	def toJavaError(self, e):
		if isinstance(e, Py4JJavaError):
			java_exception = e.java_exception
			return JavaError(self, java_exception.getClass().getName(), java_exception.getMessage(), java_exception.getStackTrace())
		return e
