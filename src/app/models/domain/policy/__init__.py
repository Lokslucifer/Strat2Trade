from dataclasses import dataclass


@dataclass
class CapitalPolicy:
    """Defines the rules and core state for managing trading capital."""
    
    # The absolute maximum capital allowed for trading (hard ceiling).
    hard_capital_limit: float      
    
    # Percentage of total capital to keep aside as a buffer (e.g., 0.2 for 20%).
    reserve_ratio: float           
    
    # If True, the system will strictly respect the hard_capital_limit.
    enforce_limit: bool 

@dataclass
class SyncPolicy:
    human_override_enabled:bool

@dataclass
class InterventionPolicy:
    strategy: str  # Clearly defines your logic
    allow_human_override: bool                  # The flag you mentioned
    alert_on_discrepancy: bool
    auto_cancel_on_corruption: bool



__all__=["CapitalPolicy","SyncPolicy","InterventionPolicy"]



