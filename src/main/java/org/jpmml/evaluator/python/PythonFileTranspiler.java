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

import java.io.Closeable;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.net.URL;
import java.net.URLClassLoader;

import com.sun.codemodel.JCodeModel;
import org.dmg.pmml.PMML;
import org.jpmml.model.PMMLUtil;
import org.jpmml.transpiler.FileTranspiler;
import org.jpmml.transpiler.TranspilerUtil;

public class PythonFileTranspiler extends FileTranspiler {

	public PythonFileTranspiler(String className, File file){
		super(className, file);
	}

	@Override
	public PMML transpile(PMML pmml) throws IOException {
		File file = getFile();

		JCodeModel codeModel = compile(translate(pmml));

		try(OutputStream os = new FileOutputStream(file)){
			TranspilerUtil.archive(codeModel, os);
		}

		// XXX
		return load((file.toURI()).toURL());
	}

	// XXX
	static
	private PMML load(URL url) throws IOException {
		URLClassLoader clazzLoader = URLClassLoader.newInstance(new URL[]{url}, (PythonFileTranspiler.class).getClassLoader());

		try {
			return PMMLUtil.load(clazzLoader);
		} finally {

			if(clazzLoader instanceof Closeable){
				Closeable closeable = (Closeable)clazzLoader;

				closeable.close();
			}
		}
	}
}
