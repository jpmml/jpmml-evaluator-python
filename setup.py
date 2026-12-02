from pathlib import Path
from setuptools import find_packages, setup

exec(open("jpmml_evaluator/metadata.py").read())

long_description = (Path(__file__).parent / "README.md") \
	.read_text(encoding = "utf-8")

setup(
	name = "jpmml_evaluator",
	version = __version__,
	description = "PMML evaluator library for Python",
	long_description = long_description,
	long_description_content_type = "text/markdown",
	author = "Villu Ruusmann",
	author_email = "villu.ruusmann@gmail.com",
	url = "https://github.com/jpmml/jpmml-evaluator-python",
	download_url = "https://github.com/jpmml/jpmml-evaluator-python/archive/" + __version__ + ".tar.gz",
	license = __license__,
	packages = find_packages(exclude = ["*.tests.*", "*.tests"]),
	package_data = {
		"jpmml_evaluator.dependencies" : ["*.jar"],
		"jpmml_evaluator.resources" : ["*.jar"]
	},
	exclude_package_data = {
		"" : ["README.md"],
	},
	entry_points={
		"console_scripts" : [
			"jpmml_evaluator=jpmml_evaluator.cli:main",
		],
	},
	python_requires = ">=3.8",
	install_requires = [
		"jpype1",
		"pandas",
		"py4j>=0.10.7",
		"pyjnius>=1.2.1"
	],
	extras_require = {
		"polars" : ["polars>=1.0.0"]
	}
)
