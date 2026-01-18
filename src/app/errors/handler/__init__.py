from functools import wraps
from errors.errors import *
from errors.manager import error_manager


def handle_external_retryable_error(func):
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        try:
            return func(self, *args, **kwargs)
        except Exception as e:
            if(isinstance(e,ExternalRetryAbleMixin)):
                return error_manager.handle_retryable_error(
                    error=e,
                    source=self,
                    func=lambda: func(self, *args, **kwargs)
                )
            raise 
    return wrapper


def handle_non_retryable_error(func):
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        try:
            return func(self, *args, **kwargs)
        except Exception as e:
            return error_manager.handle_non_retryable_error(
                error=e
            )
    return wrapper

