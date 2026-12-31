from pandas import DataFrame
from sklearn.tree import DecisionTreeClassifier
from sklearn2pmml import sklearn2pmml
from sklearn2pmml.pipeline import PMMLPipeline
from sklearn2pmml.util.pmml import make_element, PMMLElement

import pandas

def load_csv(name):
	return pandas.read_csv(name + ".csv")

def split_csv(df):
	columns = df.columns.tolist()
	return (df[columns[: -1]], df[columns[-1]])

def store_csv(df, name):
	df.to_csv(name + ".csv", index = False)

def store_pmml(pipeline, name):
	sklearn2pmml(pipeline, name + ".pmml")

def load_iris(name):
	df = load_csv(name)
	return split_csv(df)

iris_X, iris_y = load_iris("Iris")

def build_iris(classifier, name, **pmml_options):
	pipeline = PMMLPipeline([
		("classifier", classifier)
	])
	pipeline.fit(iris_X, iris_y)
	pipeline.configure(**pmml_options)
	report_output_field = PMMLElement(make_element("OutputField")) \
		.set("name", "report(probability(versicolor))") \
		.set("optype", "categorical") \
		.set("dataType", "string") \
		.set("feature", "x-report") \
		.set("x-reportField", "probability(versicolor)")
	pipeline.customize(command = "insert", xpath_expr = "/:TreeModel/:Output", pmml_element = report_output_field)
	store_pmml(pipeline, name)
	species = DataFrame(pipeline.predict(iris_X), columns = ["Species"])
	species_proba = DataFrame(pipeline.predict_proba(iris_X), columns = ["probability(setosa)", "probability(versicolor)", "probability(virginica)"])
	species = pandas.concat((species, species_proba), axis = 1)
	if pmml_options.get("winner_id", False):
		species_apply = DataFrame(classifier.apply(iris_X), columns = ["nodeId"])
		species = pandas.concat((species, species_apply), axis = 1)
	store_csv(species, name)

build_iris(DecisionTreeClassifier(max_depth = 2, random_state = 15), "DecisionTreeIris", compact = False, winner_id = True)
