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

/**
 * <p>
 * An abstract base class for proxying method invocations from Python to Java.
 * </p>
 *
 * <p>
 * Some Java backends treat instance method invocations less favourably from the GC perspective than static method invocations.
 * The temporary workaround is to proxy all instance method invocations through static helper methods.
 * </p>
 */
abstract
public class PythonJavaObjectInvoker {

	protected PythonJavaObjectInvoker(){
	}
}
