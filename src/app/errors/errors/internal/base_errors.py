from errors.errors.base import CrashError,NonCrashError

class InternalCrashError(CrashError): pass
class InternalNonCrashError(NonCrashError): pass