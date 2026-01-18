from errors.errors.base import CrashError,NonCrashError

# External mixin for consistency
class ExternalErrorMixin:
    def __init__(self, source: str, base_message: str, message: str, status_code: int=0):
        self.source = source
        self.status_code = status_code
        full_base = f"{source}:{status_code}-{base_message}"
        super().__init__(full_base, message)


# External error hierarchy
class ExternalNonCrashError(ExternalErrorMixin, NonCrashError): pass
class ExternalCrashError(ExternalErrorMixin, CrashError): pass


# Retryable & specific external errors
class ExternalRetryAbleMixin:
    pass