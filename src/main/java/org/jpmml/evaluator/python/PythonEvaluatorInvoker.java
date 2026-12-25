/*
 * Copyright (c) 2026 Villu Ruusmann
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

import java.util.List;

import org.jpmml.evaluator.Evaluator;
import org.jpmml.evaluator.InputField;
import org.jpmml.evaluator.OutputField;
import org.jpmml.evaluator.TargetField;

public class PythonEvaluatorInvoker extends PythonJavaObjectInvoker {

	private PythonEvaluatorInvoker(){
	}

	static
	public String getSummary(Evaluator evaluator){
		return evaluator.getSummary();
	}

	static
	public Evaluator verify(Evaluator evaluator){
		return evaluator.verify();
	}

	static
	public List<InputField> getInputFields(Evaluator evaluator){
		return evaluator.getInputFields();
	}

	static
	public List<TargetField> getTargetFields(Evaluator evaluator){
		return evaluator.getTargetFields();
	}

	static
	public List<OutputField> getOutputFields(Evaluator evaluator){
		return evaluator.getOutputFields();
	}
}
