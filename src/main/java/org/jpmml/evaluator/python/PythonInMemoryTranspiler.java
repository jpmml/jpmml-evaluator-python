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

import java.io.IOException;

import com.sun.codemodel.JCodeModel;
import org.dmg.pmml.PMML;
import org.jpmml.codemodel.JCodeModelClassLoader;
import org.jpmml.model.PMMLUtil;
import org.jpmml.transpiler.InMemoryTranspiler;

public class PythonInMemoryTranspiler extends InMemoryTranspiler {

	public PythonInMemoryTranspiler(String className){
		super(className);
	}

	@Override
	public PMML transpile(PMML pmml) throws IOException {
		JCodeModel codeModel = compile(translate(pmml));

		// XXX
		ClassLoader clazzLoader = new JCodeModelClassLoader((PythonInMemoryTranspiler.class).getClassLoader(), codeModel);

		return PMMLUtil.load(clazzLoader);
	}
}
