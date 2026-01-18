
from dataclasses import dataclass, is_dataclass, asdict
from typing import Optional,Any,Dict
import json

@dataclass
class TransitionSnapshot:
    """Captures pre- and post-state for auditing and explainability."""
    pre_state: Optional[Dict]=None
    post_state: Optional[Dict]=None

    def __post_init__(self):
        self.pre_state = self._sanitize(self.pre_state)
        self.post_state = self._sanitize(self.post_state)

    def _sanitize(self, value: Any):
        if value is None:
            return None
        
        # Convert dataclass → dict
        if is_dataclass(value):
            value = asdict(value)

        # Validate that it's JSON serializable
        try:
            json.dumps(value)
        except Exception as e:
            raise TypeError(
                f"TransitionSnapshot received non-serializable state: {value!r}. "
                f"Error: {str(e)}"
            )
        
        return value
    
__all__=["TransitionSnapshot"]