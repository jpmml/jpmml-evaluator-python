from unittest import TestCase

from pandas import DataFrame

import numpy
import polars

from jpmml_evaluator import _canonicalize, _canonicalizeAll

class DataTest(TestCase):

	def test_canonicalizePython(self):
		arguments = {
			"A" : int(1),
			"B" : numpy.nan,
			"C" : str("3")
		}
		canonical_arguments = _canonicalize(arguments, nan_as_missing = True)
		self.assertEqual(3, len(arguments))
		self.assertEqual(3, len(canonical_arguments))
		self.assertIsNot(arguments, canonical_arguments)
		self.assertIs(arguments["A"], canonical_arguments["A"])
		self.assertTrue(numpy.isnan(arguments["B"]))
		self.assertEqual(None, canonical_arguments["B"])
		self.assertIs(arguments["C"], canonical_arguments["C"])
		arguments = {
			"A" : int(1),
			"C" : str("3")
		}
		canonical_arguments = _canonicalize(arguments, nan_as_missing = True)
		self.assertIs(arguments, canonical_arguments)

	def test_canonicalizeAllPython(self):
		with self.assertRaises(TypeError):
			_canonicalizeAll({"X" : [float(1)]}, nan_as_missing = True)

	def test_canonicalizeAllPandas(self):
		arguments_df = DataFrame([[int(1)], [numpy.nan], [str("3")]], columns = ["X"])
		self.assertEqual(object, arguments_df["X"].dtype)
		arguments_df = _canonicalizeAll(arguments_df, nan_as_missing = True)
		self.assertEqual((3, 1), arguments_df.shape)
		self.assertEqual(object, arguments_df["X"].dtype)
		self.assertEqual([int(1), None, str("3")], arguments_df["X"].tolist())

	def test_canonicalizeAllPolars(self):
		arguments_df = polars.DataFrame({"X" : [float(1), numpy.nan, None]})
		self.assertEqual(polars.Float64, arguments_df["X"].dtype)
		self.assertEqual(1, arguments_df["X"].null_count())
		arguments_df = _canonicalizeAll(arguments_df, nan_as_missing = True)
		self.assertEqual((3, 1), arguments_df.shape)
		self.assertEqual(polars.Float64, arguments_df["X"].dtype)
		self.assertEqual([float(1), None, None], arguments_df["X"].to_list())
