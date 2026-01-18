from dataclasses import dataclass, field
from datetime import datetime


from datetime import datetime
from core.time import Clock
from models.domain.orders import NormalOrder,DiscretionaryOrderRequest,Trigger
from typing import Optional,List
from dto.broker import OrderInfoDTO,TriggerInfoDTO

@dataclass
class NormalOrderSnapshot:
    local_state:NormalOrder
    broker_state:OrderInfoDTO



@dataclass
class TriggerSnapshot:
    local_state:Trigger
    broker_state:Optional[TriggerInfoDTO]=None


@dataclass
class DiscretionaryOrderRequestSnapshot:
    local_state:DiscretionaryOrderRequest


@dataclass
class SessionSnapshot:
    """
    Stores the previous session's final state for computing diffs in the new session.
    """

    trade_position_id: int
    session_id: int

 

    # Market state at end of last session (OHLCV, indicators, etc.)
    market_state: dict

    # Position state (holdings, avg price, PnL, exposure, etc.)
    holding_state: dict

    # The agent’s last chosen action (ENTER/EXIT/MANAGE etc.)
    last_agent_actions: dict

    # Explanatory context for why agent acted (model output, logits, reasoning)
    agent_reasoning: dict

    created_at:datetime=Clock.now()


    # pending items at end of last session
    #new pending items are added which are created during between sessions

    #Past session
    #Agent decisions
    #market snapshot
    #portfolio snapshot


    #Between the sessions
    #I will use the session ids in action records
    #to fetch changes made by agent,human and system along with status of the actions and transition made by the actions
    #order,trigger and dr request executions are fetch by completion_session id


    #In the present session
    #market snapshot
    #portfolio snapshot
    #pending orders,triggers,dr request(along with real time market snapshot)

    #These 3 data are feed to agent, so it can analyse what it did, what happened and make new decisions


    #market snapshot 
    # live_orders: List[NormalOrderSnapshot]
    # live_triggers: List[TriggerSnapshot]
    # live_discretionary_requests: List[DiscretionaryOrderRequestSnapshot]

    id: Optional[int]=None

    created_at: datetime = field(default_factory=Clock.now)


__all__=["SessionSnapshot","DiscretionaryOrderRequestSnapshot","TriggerSnapshot","NormalOrderSnapshot"]