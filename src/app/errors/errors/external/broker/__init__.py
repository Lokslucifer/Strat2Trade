
from errors.errors.external.base_errors import ExternalNonCrashError

class InsufficientFundError(ExternalNonCrashError): pass

class ExternalNotFoundError(ExternalNonCrashError):pass