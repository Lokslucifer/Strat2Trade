from errors.errors.internal.base_errors import *

class OrderLimitExceededError(InternalNonCrashError):pass
class OrderAlreadyExecuted(InternalNonCrashError):pass
class InsufficientCapitalError(InternalNonCrashError):pass
class ReservationExhaustedError(InternalNonCrashError):pass
