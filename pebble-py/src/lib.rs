//! Python bindings for `pebble::Script`: load a pebble script once, then
//! call its functions by name with ordinary Python values. Built for the
//! roguelike's scripted monster AI, but generic — any host that wants to
//! hand small decision functions to embedded scripts can use this.

use pebble::value::Value;
use pyo3::exceptions::{PyTypeError, PyValueError};
use pyo3::prelude::*;

fn py_to_value(obj: &Bound<'_, PyAny>) -> PyResult<Value> {
    if obj.is_none() {
        Ok(Value::Nil)
    } else if let Ok(b) = obj.extract::<bool>() {
        Ok(Value::Bool(b))
    } else if let Ok(n) = obj.extract::<f64>() {
        Ok(Value::Number(n))
    } else if let Ok(s) = obj.extract::<String>() {
        Ok(Value::Str(std::rc::Rc::new(s)))
    } else {
        Err(PyTypeError::new_err(format!(
            "cannot pass a {} to a pebble script",
            obj.get_type().name()?
        )))
    }
}

fn value_to_py(py: Python<'_>, value: Value) -> PyResult<Py<PyAny>> {
    match value {
        Value::Nil => Ok(py.None()),
        Value::Bool(b) => Ok(pyo3::types::PyBool::new(py, b).to_owned().into_any().unbind()),
        Value::Number(n) => {
            let obj = n.into_pyobject(py)?;
            Ok(obj.into_any().unbind())
        }
        Value::Str(s) => {
            let obj = s.as_str().into_pyobject(py)?;
            Ok(obj.into_any().unbind())
        }
        other => Err(PyValueError::new_err(format!(
            "pebble script returned a {} value, which has no Python equivalent",
            other.type_name()
        ))),
    }
}

/// A loaded pebble script: its top-level `let`/`fn` bindings have already
/// run, so `call()` just invokes a named function with fresh arguments.
/// `unsendable` because pebble's values use `Rc`, not `Arc`: this must stay
/// on the Python thread that created it, which the GIL already guarantees
/// for ordinary (non-free-threaded) use.
#[pyclass(unsendable)]
struct Script {
    inner: pebble::Script,
}

#[pymethods]
impl Script {
    /// Parses and runs `source`. Raises `ValueError` on a lex/parse/runtime
    /// error from the top-level script body (e.g. a syntax error, or a
    /// top-level statement that itself fails).
    #[new]
    fn new(source: &str) -> PyResult<Self> {
        let inner = pebble::Script::load(source).map_err(PyValueError::new_err)?;
        Ok(Script { inner })
    }

    /// Calls the script's top-level function `name` with `args` (each one
    /// of None, bool, int/float, or str) and returns its result converted
    /// back to a Python value. Raises `ValueError` if the function doesn't
    /// exist, the arity is wrong, or it errors at runtime.
    #[pyo3(signature = (name, *args))]
    fn call(&mut self, py: Python<'_>, name: &str, args: Vec<Bound<'_, PyAny>>) -> PyResult<Py<PyAny>> {
        let values: Vec<Value> = args
            .iter()
            .map(py_to_value)
            .collect::<PyResult<_>>()?;
        let result = self
            .inner
            .call(name, values)
            .map_err(PyValueError::new_err)?;
        value_to_py(py, result)
    }
}

#[pymodule]
fn pebble_py(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<Script>()?;
    Ok(())
}
