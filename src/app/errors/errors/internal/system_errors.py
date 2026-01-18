
from errors.errors.internal.base_errors import *
# Specific internal crash errors
class InconsistentInternalStateError(InternalCrashError): pass
class ConfigurationError(InternalCrashError): pass
class DBError(InternalCrashError): pass