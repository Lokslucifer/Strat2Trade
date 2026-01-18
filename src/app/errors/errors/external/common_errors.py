# Retryable & specific external errors
from errors.errors.external.base_errors import ExternalNonCrashError,ExternalCrashError


class RequestRejectionError(ExternalNonCrashError): pass
class ExternalResponseSchemaInvalidError(ExternalCrashError):pass
