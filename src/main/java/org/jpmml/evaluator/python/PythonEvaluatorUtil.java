/*
 * Copyright (c) 2021 Villu Ruusmann
 *
 * This file is part of JPMML-Evaluator
 *
 * JPMML-Evaluator is free software: you can redistribute it and/or modify
 * it under the terms of the GNU Affero General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * JPMML-Evaluator is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU Affero General Public License for more details.
 *
 * You should have received a copy of the GNU Affero General Public License
 * along with JPMML-Evaluator.  If not, see <http://www.gnu.org/licenses/>.
 */
package org.jpmml.evaluator.python;

import java.io.IOException;
import java.util.AbstractMap;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ForkJoinPool;
import java.util.concurrent.ForkJoinTask;
import java.util.function.Function;
import java.util.stream.Collectors;
import java.util.stream.Stream;

import com.google.common.collect.Lists;
import com.google.common.collect.Maps;
import net.razorvine.pickle.Opcodes;
import net.razorvine.pickle.PickleException;
import net.razorvine.pickle.Pickler;
import net.razorvine.pickle.Unpickler;
import net.razorvine.pickle.objects.ClassDict;
import numpy.core.Scalar;
import numpy.core.ScalarUtil;
import org.jpmml.evaluator.Evaluator;
import org.jpmml.evaluator.EvaluatorFunction;
import org.jpmml.evaluator.EvaluatorUtil;
import org.jpmml.evaluator.ResultField;
import org.jpmml.evaluator.ResultTableCollector;
import org.jpmml.evaluator.Table;
import org.jpmml.evaluator.TableCollector;
import org.jpmml.python.PickleUtil;
import org.jpmml.python.PythonUnpickler;

public class PythonEvaluatorUtil {

	private PythonEvaluatorUtil(){
	}

	static
	public byte[] evaluate(Evaluator evaluator, byte[] dictBytes, boolean nanAsMissing, String[] dropColumns) throws IOException {
		Map<String, ?> arguments = (Map)unpickle(dictBytes);

		Map<String, ?> results = evaluate(evaluator, arguments, nanAsMissing, dropColumns != null ? toSet(dropColumns) : null);

		return pickle(results);
	}

	static
	public Map<String, ?> evaluate(Evaluator evaluator, Map<String, ?> arguments, boolean nanAsMissing, Set<String> dropColumns){
		Map<String, Object> pmmlArguments = new AbstractMap<String, Object>(){

			@Override
			public Object get(Object key){
				Object value = arguments.get(key);

				return toJavaValue(value, nanAsMissing);
			}

			@Override
			public Set<Entry<String, Object>> entrySet(){
				Maps.EntryTransformer<String, Object, Object> entryTransformer = new Maps.EntryTransformer<String, Object, Object>(){

					@Override
					public Object transformEntry(String key, Object value){
						return toJavaValue(value, nanAsMissing);
					}
				};

				Map<String, Object> javaArguments = Maps.transformEntries(arguments, entryTransformer);

				return javaArguments.entrySet();
			}
		};

		Map<String, ?> pmmlResults = (evaluator != null ? evaluator.evaluate(pmmlArguments) : pmmlArguments);

		Map<String, ?> results = EvaluatorUtil.decodeAll(pmmlResults);

		if(dropColumns != null){
			(results.keySet()).removeAll(dropColumns);
		}

		return results;
	}

	static
	public byte[] evaluateAll(Evaluator evaluator, byte[] dictBytes, boolean nanAsMissing, String[] dropColumns, int parallelism) throws IOException {
		Map<String, ?> argumentsDict = (Map)unpickle(dictBytes);

		Map<String, ?> resultsDict = evaluateAll(evaluator, argumentsDict, nanAsMissing, (dropColumns != null ? toSet(dropColumns) : null), parallelism);

		return pickle(resultsDict);
	}

	static
	public Map<String, ?> evaluateAll(Evaluator evaluator, Map<String, ?> argumentsDict, boolean nanAsMissing, Set<String> dropColumns, int parallelism){
		Table argumentsTable = parseDict(argumentsDict, nanAsMissing);

		Function<Map<String, ?>, Object> function;

		TableCollector tableCollector;

		if(evaluator != null){
			function = new EvaluatorFunction(evaluator);

			List<ResultField> resultFields = Stream.concat(
					(evaluator.getTargetFields()).stream(),
					(evaluator.getOutputFields()).stream()
				)
				.filter(resultField -> {
					String name = resultField.getName();

					if(dropColumns != null && dropColumns.contains(name)){
						return false;
					}

					return true;
				})
				.collect(Collectors.toList());

			tableCollector = new ResultTableCollector(resultFields, true);
		} else

		{
			// (Re-)materialize the data record
			function = (arguments) -> new LinkedHashMap<>(arguments);

			tableCollector = new TableCollector(){

				@Override
				protected Table createFinisherTable(int initialSize){
					return super.createFinisherTable(initialSize);
				}

				@Override
				protected Table.Row createFinisherRow(Table table){
					Table.Row result = table.new Row(0, -1){

						@Override
						public Object put(String key, Object value){

							if(dropColumns != null && dropColumns.contains(key)){
								return null;
							}

							return super.put(key, value);
						}
					};

					return result;
				}
			};
		}

		Table resultsTable;

		if(parallelism == -1){
			resultsTable = argumentsTable.parallelStream()
				.map(function)
				.collect(tableCollector);
		} else

		if(parallelism == 1){
			resultsTable = argumentsTable.stream()
				.map(function)
				.collect(tableCollector);
		} else

		{
			ForkJoinPool forkJoinPool = new ForkJoinPool(parallelism);

			ForkJoinTask<Table> forkJoinTask = ForkJoinTask.adapt(() -> {
				return argumentsTable.parallelStream()
					.map(function)
					.collect(tableCollector);
			});

			try {
				resultsTable = forkJoinPool.invoke(forkJoinTask);
			} finally {
				forkJoinPool.shutdown();
			}
		}

		return formatDict(resultsTable);
	}

	static
	private Object toJavaValue(Object value, boolean nanAsMissing){
		Object javaValue = toJavaPrimitive(value);

		if(nanAsMissing){

			if(isNaN(javaValue)){
				return null;
			}
		}

		return javaValue;
	}

	static
	public Object toJavaPrimitive(Object value){

		if(value == null){
			return value;
		} // End if

		if(value instanceof String){
			return value;
		} else

		if(value instanceof Boolean){
			return value;
		} else

		if(value instanceof Number){
			return value;
		} else

		if(value instanceof Scalar){
			Scalar scalar = (Scalar)value;

			return ScalarUtil.decode(scalar);
		} else

		if(value instanceof ClassDict){
			ClassDict classDict = (ClassDict)value;

			throw new IllegalArgumentException("Python type " + classDict.getClassName() + " is not supported");
		} else

		{
			throw new IllegalArgumentException("Java type " + (value.getClass()).getName() + " is not supported");
		}
	}

	static
	private boolean isNaN(Object value){

		if(value instanceof Float){
			Float floatValue = (Float)value;

			return floatValue.isNaN();
		} else

		if(value instanceof Double){
			Double doubleValue = (Double)value;

			return doubleValue.isNaN();
		} else

		{
			return false;
		}
	}

	static
	private <E> Set<E> toSet(E[] values){

		if(values.length == 0){
			return Collections.emptySet();
		} else

		if(values.length == 1){
			return Collections.singleton(values[0]);
		} else

		{
			return new HashSet<>(Arrays.asList(values));
		}
	}

	static
	private Table parseDict(Map<String, ?> dict, boolean nanAsMissing){
		List<String> columns = (List)dict.get("columns");
		List<List<?>> data = (List)dict.get("data");

		if(columns.size() != data.size()){
			throw new IllegalArgumentException();
		}

		Table result = new Table(columns, 256);

		for(int i = 0; i < columns.size(); i++){
			String column = columns.get(i);
			List<?> values = data.get(i);

			if(nanAsMissing){
				values = Lists.transform(values, value -> (isNaN(value) ? null : value));
			}

			result.setValues(column, values);
		}

		return result;
	}

	static
	public Map<String, ?> formatDict(Table table){
		List<String> columns = table.getColumns();
		List<List<?>> data = new ArrayList<>();

		for(int i = 0; i < columns.size(); i++){
			String column = columns.get(i);
			List<?> values = table.getValues(column);

			data.add(values);
		}

		List<String> errors = null;

		if(table.hasExceptions()){
			List<Exception> exceptions = table.getExceptions();

			errors = exceptions.stream()
				.map(exception -> (exception != null ? exception.toString() : null))
				.collect(Collectors.toList());
		}

		Map<String, List<?>> result = new HashMap<>();
		result.put("columns", columns);
		result.put("data", data);
		result.put("errors", errors);

		return result;
	}

	static
	private Object unpickle(byte[] bytes) throws IOException {
		PythonUnpickler unpickler = new PythonUnpickler(){

			@Override
			protected Object dispatch(short key) throws PickleException, IOException {

				// XXX: The default implementation calls ArrayList#trimToSize() after every batch of appended elements,
				// which makes the unpickling of long lists quadratic
				if(key == Opcodes.APPENDS){
					List<Object> values = super.stack.pop_all_since_marker();

					List<Object> list = (List<Object>)super.stack.peek();
					list.addAll(values);

					return Unpickler.NO_RETURN_VALUE;
				} else

				{
					return super.dispatch(key);
				}
			}
		};

		return unpickler.loads(bytes);
	}

	static
	private byte[] pickle(Object object) throws IOException {
		Pickler pickler = new Pickler();

		return pickler.dumps(object);
	}

	static {
		ClassLoader clazzLoader = PythonEvaluatorUtil.class.getClassLoader();

		PickleUtil.init(clazzLoader, "python2pmml.properties");
	}
}