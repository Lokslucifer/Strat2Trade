from enum import Enum



class DiscretionaryRequestStatus(str, Enum):
    # CREATED = "CREATED"        # Intent created, not processed
    PENDING = "PENDING"  # Sent / being handled
    CANCELED = "CANCELED"      # Explicitly canceled
    EXPIRED = "EXPIRED"        # TTL exceeded (optional)
    COMPLETED = "COMPLETED"    # Successfully resulted in action


__all__=["DiscretionaryRequestStatus"]