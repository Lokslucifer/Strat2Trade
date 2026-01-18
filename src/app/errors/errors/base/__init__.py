from typing import Optional

class Error(Exception):
    """Base class for all custom errors."""
    def __init__(self, base_message: str, message: str):
        self.base_message = base_message
        self.message = message
        super().__init__(f"[{base_message}] {message}")

    def __str__(self):
        return f"[{self.base_message}] {self.message}"


# Base hierarchy
class CrashError(Error): pass
class NonCrashError(Error): pass