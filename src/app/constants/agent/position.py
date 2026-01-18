from enum import Enum

class TradePositionState(str, Enum):
    START="START"
    ENTRY = "ENTRY"
    MANAGEMENT = "MANAGEMENT"
    EXIT = "EXIT"
    END="END"

class TradePositionStatus(str, Enum):
    # The trade is live and the agent is actively managing it (moving SL/TP, scaling, etc.)
    OPEN = "OPEN"

    # A discrepancy was found; the agent has withdrawn control and blocked the symbol.
    # Awaits manual human resolution.
    QUARANTINED = "QUARANTINED"

    # The trade has reached a terminal state (Filled, Closed, or Abandoned).
    # It is no longer being tracked for real-time management.
    CLOSED = "CLOSED"


__all__=["TradePositionState","TradePositionStatus"]