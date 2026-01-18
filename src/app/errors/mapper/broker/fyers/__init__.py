from constants.external.source import ExternalSource
from errors.errors import (
    ConfigurationError,
    InternalInvalidInputError,
    ExternalCrashError,
    ExternalNonCrashError,
    AuthenticationError,
    RateLimitingError,
    ExternalServerError
)

#Request Sent to broker
#stoped at gateway->authentication,ratelimiting,configuration,token corruption
#Processed->rejected,invalid,permission denied
#Unknown->External server errors,unknown error
#Crash Should happen  when there is ambiguity in internal state,
#Or needed external services are not available
#I need two base errors indicating this
#ExternalService Error and Ambiguity error
def map_status_to_error(status_code: int, base_message: str, message: str):
    """
    Maps external API status codes to internal error classes.
    Raises the appropriate error with contextual info.
    """
    source=f"{ExternalSource.BROKER}-Fyers"

    # --- 4xx Client Errors ---
    if status_code in (400, -50, -51, -53, -300):  # Invalid request or bad input
        raise InternalInvalidInputError(f"{source}-{base_message}", f"Invalid request or parameters. {message}")

    elif status_code in (401, -8, -17):  # Token expired, invalid, or inconsistent
        raise AuthenticationError(source, base_message, f"Authentication failed. {message}", status_code)

    elif status_code == -15:  # Corrupted token
        raise ExternalCrashError(source, base_message, f"Invalid token provided (corrupted). {message}", status_code)

    elif status_code == 403:  # Permission issue
        raise ExternalCrashError(source, base_message, f"Permission denied. {message}", status_code)

    elif status_code == 429:  # Rate limit exceeded
        raise RateLimitingError(source, base_message, f"Rate limit exceeded. {message}", status_code)

    # --- 5xx Server Errors ---
    elif status_code in (500, -16):  # Server-side authentication or internal failure
        raise ExternalServerError(source, base_message, f"Server error or authentication backend down. {message}", status_code)

    # --- Configuration / Environment Issues ---
    elif status_code == -352:
        raise ConfigurationError(base_message, f"Invalid app ID or configuration. {message}")

    # --- Persistent or rejected requests ---
    elif status_code == -99:
        raise ExternalNonCrashError(source, base_message, f"Request rejected by external system. {message}", status_code)

    # --- Fallback for unexpected status codes ---
    else:
        raise ExternalNonCrashError(source, base_message, f"Unhandled status code {status_code}. {message}", status_code)
