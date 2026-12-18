/* Example SWIG interface file (enabled only through [tool.pyseed.interop]). */
%module pyseed_api

%{
#include "pyseed/_native/api.h"
%}

%include "pyseed/_native/api.h"
