JPMML-Evaluator-Python [![Build Status](https://github.com/jpmml/jpmml-evaluator-python/workflows/pytest/badge.svg)](https://github.com/jpmml/jpmml-evaluator-python/actions?query=workflow%3A%22pytest%22)
======================

PMML evaluator library for Python.

# Features #

This package provides Python wrapper classes and functions for the [JPMML-Evaluator](https://github.com/jpmml/jpmml-evaluator) library.

# Prerequisites #

* Java Platform, Standard Edition 11 or newer.
* Python 3.8 or newer.

# Installation #

Installing a release version from PyPI:

```
pip install jpmml_evaluator
```

Installing a release version with Polars support:

```
pip install "jpmml_evaluator[polars]"
```

Alternatively, installing the latest snapshot version from GitHub:

```
pip install --upgrade git+https://github.com/jpmml/jpmml-evaluator-python.git
```

# Usage #

## Command-line application ##

The `jpmml_evaluator` module is executable.
The main application loads the model from the PMML file, and scores all data records from the input CSV file or stream; scoring results are written to the output CSV file or stream:

```
python -m jpmml_evaluator DecisionTreeIris.pmml --input Iris.csv --output DecisionTreeIris.csv
```

If the input CSV file (`-i` or `--input`) and/or the output CSV file (`-o` or `--output`) is not specified, then system input (`sys.stdin`) and system output (`sys.stdout`), respectively, are assumed:

```
python -m jpmml_evaluator DecisionTreeIris.pmml < Iris.csv > DecisionTreeIris.csv
```

Getting help:

```
python -m jpmml_evaluator --help
```

On some platforms, the [Pip](https://pypi.org/project/pip/) package installer additionally makes the main application available as a top-level command:

```
jpmml_evaluator DecisionTreeIris.pmml < Iris.csv > DecisionTreeIris.csv
```

## Library ##

### Java-to-Python API mapping ###

Guiding principles:

1. Java package prefix `org.jpmml.evaluator` becomes Python package prefix `jpmml_evaluator`.
2. Java classes and interfaces become Python classes with the same name.
3. Java methods become Python methods with the same name. In case of method overloading, the names of Python methods may have a disambiguating suffix (eg. `loadFile`, `loadInputStream`) appended to them.
4. Java parameter types become Python parameter types.

For example, the Java method `org.jpmml.evaluator.Evaluator#evaluate(Map<String, ?> arguments)` has become a Python method `jpmml_evaluator.Evaluator.evaluate(arguments: dict)`.

### Java backend ###

The communication with the JPMML-Evaluator library is managed by a `jpmml_evaluator.JavaBackend` object.

Currently, it's possible to choose between three backend implementations:

| &nbsp; | JPype | PyJNIus | Py4J |
|--------|-------|---------|------|
| GitHub project page | [jpype-project/jpype](https://github.com/jpype-project/jpype) | [kivy/pyjnius](https://github.com/kivy/pyjnius) | [bartdag/py4j](https://github.com/bartdag/py4j) |
| Python package | `jpype1` | `pyjnius` | `py4j` |
| Implementation class | `jpmml_evaluator \` `.jpype.JPypeBackend` | `jpmml_evaluator \` `.pyjnius.PyJNIusBackend` | `jpmml_evaluator \` `.py4j.Py4JBackend` |
| Implementation class alias | `"jpype"` | `"pyjnius"` | `"py4j"` |
| Type | Local JVM via JNI | Local JVM via JNI | Local or remote JVM via TCP/IP sockets |
| Restartable | No | No | Yes |

For performance comparison, see the Benchmarking section below.

All three backends work on Linux, macOS (both Apple Silicon and Intel) and Windows.
For JNI-based backends (ie. JPype and PyJNIus) it is critical to ensure that the Python interpreter and the JVM are of the same architecture.
This is a common pitfall on Apple Silicon Macs when mixing native (`arm64`) and emulated (`x86_64`, via Rosetta) applications.

The chosen backend starts the JVM automatically when it is first needed (ie. lazy start).
If you need to pass specific configuration options to the JVM, then start the JVM explicitly beforehand:

```python
from jpmml_evaluator.jpype import JPypeBackend

JPypeBackend.createJVM(jvm_options = ["-Xmx4G"])
```

Use the same approach to set up a custom classpath (eg. Java UDF libraries together with their supporting libraries):

```python
from jpmml_evaluator.jpype import JPypeBackend

JPypeBackend.createJVM(user_classpath = ["udf-library.jar", "udf-library-support.jar"])
```

The `createJVM` class method is available on all backend classes (ie. `JPypeBackend`, `PyJNIusBackend` and `Py4JBackend`).

### Workflow ###

Building a verified model evaluator from a PMML file:

```python
from jpmml_evaluator import make_evaluator

evaluator = make_evaluator("DecisionTreeIris.pmml") \
	.verify()
```

Printing model summary and schema:

```python
print("Summary: " + evaluator.getSummary())

inputFields = evaluator.getInputFields()
print("Input fields: " + str([inputField.getName() for inputField in inputFields]))

targetFields = evaluator.getTargetFields()
print("Target field(s): " + str([targetField.getName() for targetField in targetFields]))

outputFields = evaluator.getOutputFields()
print("Output fields: " + str([outputField.getName() for outputField in outputFields]))
```

Evaluating a single data record:

```python
from jpmml_evaluator import JavaError

arguments = {
	"Sepal.Length" : 5.1,
	"Sepal.Width" : 3.5,
	"Petal.Length" : 1.4,
	"Petal.Width" : 0.2
}

try:
	results = evaluator.evaluate(arguments)
	print(results)
except JavaError as je:
	pass
```

Evaluating a collection of data records:

```python
import pandas

arguments_df = pandas.read_csv("Iris.csv", sep = ",")

results_df = evaluator.evaluateAll(arguments_df, error_col = "errors")
print(results_df)

# The error column is added to the results DataFrame only if there was something erroneous happening
errors = results_df["errors"] if "errors" in results_df.columns else None
if errors is not None:
	pass
```

Alternatively, getting the results DataFrame and errors Series as separate objects:

```python
results_df, errors = evaluator.evaluateAll(arguments_df, error_col = None)
print(results_df)

if errors is not None:
	pass
```

The `evaluateAll` method also supports Polars DataFrame arguments and results:

```python
import polars

arguments_df = polars.read_csv("Iris.csv")

results_df = evaluator.evaluateAll(arguments_df)
print(results_df)
```

Closing the model evaluator (to release all its references to Java objects, making them available for Java-side garbage collection and eventually class unloading):

```python
evaluator.close()
```

A closed model evaluator cannot be used or reopened.

Prefer managing the model evaluator using the `with` statement, which closes it automatically both on normal and exceptional exit from the block:

```python
with make_evaluator("DecisionTreeIris.pmml") as evaluator:
	evaluator.verify()

	results_df = evaluator.evaluateAll(arguments_df)
	print(results_df)
```

### Transpilation ###

This package includes the [JPMML-Transpiler](https://github.com/jpmml/jpmml-transpiler) library, which can translate and compile PMML XML documents into Java source- and bytecode.

Transpiled models are faster to evaluate than interpreted models.
For tree ensemble models (such as XGBoost and LightGBM) the speed-up is several-fold, reaching and even surpassing native ML framework performance.

Enable transpilation by setting the `transpile` parameter.
A truthy parameter value performs the job in memory, whereas a path-like parameter value additionally materializes the interim Java source and bytecode files as a Java ARchive (JAR) file in the specified location:

```python
evaluator = make_evaluator("DecisionTreeIris.pmml", transpile = "/path/to/DecisionTreeIris.jar")
```

Transpiled models are loaded by custom Java class loaders, which avoids Java class naming conflicts (eg. the same PMML XML document transpiled many times), and makes dynamic and fine-grained unloading possible.
The latter is critical for hot-swapping models in long-running applications.

### Multi-processing ###

A JVM does not survive the forking of a Python process (eg. the `fork` start method of the `multiprocessing` module).
Therefore, it is **not** possible to create a model evaluator centrally in the parent process, and then pass it down to child processes.

Instead, create model evaluators in child processes, while ensuring that each child process starts and uses its own JVM for that.

The `spawn` and `forkserver` start methods work with any Java backend.
The `fork` start method works with any Java backend provided that the parent process has not started a JVM itself; otherwise, it only works with the Py4J backend.

An example:

```python
from multiprocessing import get_context

def evaluate(arguments):
	from jpmml_evaluator import make_evaluator

	with make_evaluator("DecisionTreeIris.pmml") as evaluator:
		return evaluator.evaluate(arguments)

if __name__ == "__main__":
	context = get_context("spawn")
	with context.Pool(4) as pool:
		results = pool.map(evaluate, [{"Sepal.Length" : 5.1, "Sepal.Width" : 3.5, "Petal.Length" : 1.4, "Petal.Width" : 0.2}])
		print(results)
```

### Multi-threading ###

All three backends are thread-safe.
The JVM is started exactly once, even if many threads attempt to do it concurrently.

Model evaluators are also thread-safe.

However, the parallel evaluation of datasets should still be left to the Java realm (not Python).
Use the `parallelism` parameter of the `Evaluator.evaluateAll()` method to control the number of Java worker threads:

```python
# Use as many worker threads as there are processors (default)
results_df = evaluator.evaluateAll(arguments_df, parallelism = -1)

# Use at most four worker threads
results_df = evaluator.evaluateAll(arguments_df, parallelism = 4)

# Evaluate sequentially in the calling thread
results_df = evaluator.evaluateAll(arguments_df, parallelism = 1)
```

The Python global interpreter lock (GIL) is released for the duration of the Java method invocation, letting other Python threads run in the meantime.

## Benchmarking ##

The `examples/benchmark.py` script evaluates a model with all three backends, and reports the timings in microseconds per data record (min -- median of five repetitions; smaller is better).

Results for JPMML-Evaluator-Python 0.17.0, Python 3.11.15, Pandas 2.2.3, Java 21.0.10, 22 CPUs:

| &nbsp; | JPype | PyJNIus | Py4J |
|--------|-------|---------|------|
| Python package | `jpype1==1.8.1` | `pyjnius==1.9.0` | `py4j==0.10.9.9` |

### Small batch ###

Benchmarking the `DecisionTreeIris.pmml` model with the `Iris.csv` dataset (150 data records):

```
python -m examples.benchmark DecisionTreeIris.pmml Iris.csv
```

| Interpreted model | JPype | PyJNIus | Py4J |
|-------------------|-------|---------|------|
| `evaluate(X)` | 9.88 -- 12.11 | 13.60 -- 15.67 | 103.53 -- 106.91 |
| `evaluateAll(X, parallelism = 1)` | 12.90 -- 13.37 | 13.06 -- 13.50 | 17.27 -- 19.55 |
| `evaluateAll(X, parallelism = -1)` | 14.11 -- 16.72 | 13.10 -- 14.50 | 18.33 -- 21.75 |

### Large batch ###

Benchmarking the same model with the `Iris.csv` dataset repeated a thousand times (150 000 data records):

```
python -m examples.benchmark DecisionTreeIris.pmml Iris.csv --multiplier 1000
```

| Interpreted model | JPype | PyJNIus | Py4J |
|-------------------|-------|---------|------|
| `evaluate(X)` | 10.59 -- 10.68 | 12.58 -- 12.62 | 96.41 -- 108.11 |
| `evaluateAll(X, parallelism = 1)` | 2.88 -- 2.94 | 2.86 -- 3.01 | 5.72 -- 5.95 |
| `evaluateAll(X, parallelism = -1)` | 2.21 -- 2.53 | 2.22 -- 2.33 | 4.93 -- 5.05 |

# License #

JPMML-Evaluator-Python is licensed under the terms and conditions of the [GNU Affero General Public License, Version 3.0](https://www.gnu.org/licenses/agpl-3.0.html).
For a quick summary of your rights ("Can") and obligations ("Cannot" and "Must") under AGPLv3, please refer to [TLDRLegal](https://tldrlegal.com/license/gnu-affero-general-public-license-v3-(agpl-3.0)).

If you would like to use JPMML-Evaluator-Python in a proprietary software project, then it is possible to enter into a licensing agreement which makes it available under the terms and conditions of the [BSD 3-Clause License](https://opensource.org/licenses/BSD-3-Clause) instead.

# Additional information #

JPMML-Evaluator-Python is developed and maintained by Openscoring Ltd, Estonia.

Interested in using JPMML software in your software? Please contact [info@openscoring.io](mailto:info@openscoring.io)
