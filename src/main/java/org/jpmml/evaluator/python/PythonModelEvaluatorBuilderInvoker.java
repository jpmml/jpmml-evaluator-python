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

import org.jpmml.evaluator.ModelEvaluator;
import org.jpmml.evaluator.ModelEvaluatorBuilder;
import org.jpmml.evaluator.ValueFactoryFactory;

public class PythonModelEvaluatorBuilderInvoker extends PythonJavaObjectInvoker {

	protected PythonModelEvaluatorBuilderInvoker(){
	}

	static
	public ModelEvaluatorBuilder setValueFactoryFactory(ModelEvaluatorBuilder modelEvaluatorBuilder, ValueFactoryFactory valueFactoryFactory){
		return modelEvaluatorBuilder.setValueFactoryFactory(valueFactoryFactory);
	}

	static
	public boolean getCheckSchema(ModelEvaluatorBuilder modelEvaluatorBuilder){
		return modelEvaluatorBuilder.getCheckSchema();
	}

	static
	public ModelEvaluatorBuilder setCheckSchema(ModelEvaluatorBuilder modelEvaluatorBuilder, boolean checkSchema){
		return modelEvaluatorBuilder.setCheckSchema(checkSchema);
	}

	static
	public ModelEvaluator<?> build(ModelEvaluatorBuilder modelEvaluatorBuilder){
		return modelEvaluatorBuilder.build();
	}
}
