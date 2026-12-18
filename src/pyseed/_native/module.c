/* Example CPython extension for [tool.pyseed.foreign].extensions (disabled by default). */
#define PY_SSIZE_T_CLEAN
#include <Python.h>

#include "api.h"

static PyObject *native_add(PyObject *self, PyObject *args) {
    int a = 0;
    int b = 0;
    (void)self;
    if (!PyArg_ParseTuple(args, "ii", &a, &b)) {
        return NULL;
    }
    return PyLong_FromLong(pyseed_add(a, b));
}

static PyMethodDef native_methods[] = {
    {"add", native_add, METH_VARARGS, "Add two integers in C."},
    {NULL, NULL, 0, NULL},
};

static struct PyModuleDef native_module = {
    PyModuleDef_HEAD_INIT,
    "_native_c",
    "Example C extension module.",
    -1,
    native_methods,
};

PyMODINIT_FUNC PyInit__native_c(void) { return PyModule_Create(&native_module); }
