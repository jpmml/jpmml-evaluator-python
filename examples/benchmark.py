from argparse import ArgumentParser
from importlib.metadata import version
from multiprocessing import get_context
from timeit import Timer

import gc
import os
import pandas
import platform
import statistics

from jpmml_evaluator import __version__, make_evaluator
from jpmml_evaluator.tests import _resource

evaluate_stmt = """
for row in rows:
	evaluator.evaluate(row)
"""

evaluateAll_stmt = """
evaluator.evaluateAll(df, parallelism = 1)
"""

def benchmark(pmml_file, csv_file, backend, multiplier, repeat):
	evaluator = make_evaluator(pmml_file, backend = backend) \
		.verify()

	df = pandas.read_csv(csv_file)
	df = pandas.concat([df] * multiplier, ignore_index = True)

	rows = df.to_dict(orient = "records")

	number = max(1, 100 // multiplier)

	def _run(stmt):
		timer = Timer(stmt = stmt, setup = "gc.enable()", globals = {"gc" : gc, "evaluator" : evaluator, "df" : df, "rows" : rows})
		timer.timeit(number = 1)
		timings = timer.repeat(repeat = repeat, number = number)
		timings = [timing / (number * len(rows)) * 1e6 for timing in timings]
		return (min(timings), statistics.median(timings))

	return {
		"java" : str(evaluator.backend.staticInvoke("java.lang.System", "getProperty", "java.version")),
		"rows" : len(rows),
		"evaluate(X)" : _run(evaluate_stmt),
		"evaluateAll(X, parallelism = 1)" : _run(evaluateAll_stmt),
		"evaluateAll(X, parallelism = -1)" : _run(evaluateAll_stmt.replace("parallelism = 1", "parallelism = -1"))
	}

if __name__ == "__main__":
	parser = ArgumentParser(description = "Benchmark Java backends")
	parser.add_argument("pmml_file", help = "PMML file")
	parser.add_argument("csv_file", help = "CSV file")
	parser.add_argument("--backends", nargs = "+", default = ["jpype", "pyjnius", "py4j"], help = "Java backend aliases")
	parser.add_argument("--multiplier", type = int, default = 1, help = "Number of times the CSV data is repeated")
	parser.add_argument("--repeat", type = int, default = 5, help = "Number of timing repetitions")
	args = parser.parse_args()

	pmml_file = args.pmml_file if os.path.isfile(args.pmml_file) else _resource(args.pmml_file)
	csv_file = args.csv_file if os.path.isfile(args.csv_file) else _resource(args.csv_file)

	context = get_context("spawn")

	results = {}
	for backend in args.backends:
		with context.Pool(processes = 1) as pool:
			results[backend] = pool.apply(benchmark, (pmml_file, csv_file, backend, args.multiplier, args.repeat))

	names = ["evaluate(X)", "evaluateAll(X, parallelism = 1)", "evaluateAll(X, parallelism = -1)"]

	packages = {
		"jpype" : "jpype1",
		"pyjnius" : "pyjnius",
		"py4j" : "py4j"
	}

	print("JPMML-Evaluator-Python {}, Python {}, Pandas {}, Java {}, {} CPUs".format(__version__, platform.python_version(), pandas.__version__, ", ".join(sorted(set(result["java"] for result in results.values()))), os.cpu_count()))
	print("{} with {} data records, microseconds per data record (min -- median)".format(os.path.basename(pmml_file), results[args.backends[0]]["rows"]))
	print()
	print("| &nbsp; | " + " | ".join(args.backends) + " |")
	print("|--------|" + "|".join("-" * (len(backend) + 2) for backend in args.backends) + "|")
	print("| Python package | " + " | ".join("`{}=={}`".format(package, version(package)) for package in [packages[backend] for backend in args.backends]) + " |")
	for name in names:
		print("| `{}` | ".format(name) + " | ".join("{:.2f} -- {:.2f}".format(*results[backend][name]) for backend in args.backends) + " |")
