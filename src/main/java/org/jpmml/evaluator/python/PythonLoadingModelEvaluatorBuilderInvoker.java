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

import java.io.File;
import java.io.IOException;
import java.io.InputStream;

import javax.xml.parsers.ParserConfigurationException;

import jakarta.xml.bind.JAXBException;
import org.jpmml.evaluator.LoadingModelEvaluatorBuilder;
import org.jpmml.evaluator.PMMLTransformer;
import org.xml.sax.SAXException;

public class PythonLoadingModelEvaluatorBuilderInvoker extends PythonModelEvaluatorBuilderInvoker {

	private PythonLoadingModelEvaluatorBuilderInvoker(){
	}

	static
	public boolean getLocatable(LoadingModelEvaluatorBuilder loadingModelEvaluatorBuilder){
		return loadingModelEvaluatorBuilder.getLocatable();
	}

	static
	public LoadingModelEvaluatorBuilder setLocatable(LoadingModelEvaluatorBuilder loadingModelEvaluatorBuilder, boolean locatable){
		return loadingModelEvaluatorBuilder.setLocatable(locatable);
	}

	static
	public boolean getMutable(LoadingModelEvaluatorBuilder loadingModelEvaluatorBuilder){
		return loadingModelEvaluatorBuilder.getMutable();
	}

	static
	public LoadingModelEvaluatorBuilder setMutable(LoadingModelEvaluatorBuilder loadingModelEvaluatorBuilder, boolean mutable){
		return loadingModelEvaluatorBuilder.setMutable(mutable);
	}

	static
	public LoadingModelEvaluatorBuilder load(LoadingModelEvaluatorBuilder loadingModelEvaluatorBuilder, File file) throws IOException, ParserConfigurationException, SAXException, JAXBException {
		return loadingModelEvaluatorBuilder.load(file);
	}

	static
	public LoadingModelEvaluatorBuilder load(LoadingModelEvaluatorBuilder loadingModelEvaluatorBuilder, InputStream is) throws ParserConfigurationException, SAXException, JAXBException {
		return loadingModelEvaluatorBuilder.load(is);
	}

	static
	public <E extends Exception> LoadingModelEvaluatorBuilder transform(LoadingModelEvaluatorBuilder loadingModelEvaluatorBuilder, PMMLTransformer<E> transformer) throws E {
		return loadingModelEvaluatorBuilder.transform(transformer);
	}
}
