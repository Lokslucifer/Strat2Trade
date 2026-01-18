from repository.containers import AllDBContainer
from repository.base import UnitOfWork,DBManagerInterface
from data_fetcher.market import MarketDataFetcher
from execution_engine.reservation_manager import ReservationManager
from models.domain import WatchList,WatchItem,Strategy
from models.llm_state import *
from typing import List,Tuple
from constants.raw_data import IndicatorType
from constants.market import TimeInterval
from constants.agent import TimeFrameLevel
from constants.order import OrderType
from models.domain import *
from models.memory import *

from core.decision_engine.position_state_machine import PositionStateMachine

from core.decision_engine.state_builder import ContextBuilder
from core.utils import calculate_buy_slipped_entry_price

from errors.errors import InconsistentInternalStateError


# def calculate_buy_slipped_entry_price(
# ,
#     market_price: float
# ) -> float:

#     slipped_price = entry_price * (1 + SLIPPAGE_PCT / 100)
#     slipped_price = math.ceil(slipped_price * 10000) / 10000  # 4-decimal precision
#     return slipped_price

# cp

def calculate_rr_ratio(
    estimated_plan: EstimatedEntryExit,
    market_price: float
) -> float:

    entry_plan = estimated_plan.entry.order_details
    risk_plan = estimated_plan.exit  # ✅ Correct source of SL/TP

    entry_price = calculate_buy_slipped_entry_price(
        order_type=entry_plan.order_type,
        limit_price=entry_plan.limit_price,
        stop_price=entry_plan.stop_price,
        market_price=market_price,
    )

    take_profit = risk_plan.take_profit
    stop_loss = risk_plan.stop_loss

    # ✅ Hard validation for LONG-only logic
    if stop_loss >= entry_price:
        return 0.0  # Invalid long structure

    if take_profit <= entry_price:
        return 0.0  # No upside

    risk = entry_price - stop_loss
    reward = take_profit - entry_price

    if risk <= 0:
        return 0.0

    rr_ratio = reward / risk
    return round(rr_ratio, 4)

# class SignalScreener:
# class SignalRanker:
    
class SetUpScouter:

    def __init__(
        self,
        db_manager: DBManagerInterface,
        db: AllDBContainer,
        context_builder: ContextBuilder
    ):
        self.db = db
        self.db_manager=db_manager

        # Agent Workflow (correct naming)
        self.strategy_identifier=None

        self.context_builder = context_builder

        # Risk Filters
        self.min_rr_ratio = 1.5
        self.min_confidence_score = 0.6

    def scout(self,watch_list_id:int):
        with UnitOfWork(self.db_manager) as uow:
            watch_list=self.db.watch_list.get_by_id(id=watch_list_id,uow=uow)
            watch_items=self.db.watch_item.find_all_non_active_by_watch_list_id(watch_list_id=watch_list_id,uow=uow)
            strategies=self.db.strategy.find_all_by_watch_list_id(watch_list_id=watch_list_id,uow=uow)

        available_slots=watch_list.max_trade_positions_limit-watch_list.trade_positions_active
        if(available_slots<0):
            raise InconsistentInternalStateError()
        
        if available_slots==0:
            return 
        

    def _screen_based_strategy(self,watch_items:List[WatchItem],watch_list:WatchList,strategies:List[Strategy]):
        signals=[]
        for watch_item in watch_items:
            context=self.context_builder.build_context_for_strategy_identifier(watch_item=watch_item,watch_list=watch_list,strategies=strategies)

            signal=self.strategy_identifer.run(context)






        

    # ---------------------------
    # Metrics
    # ---------------------------



    # ---------------------------
    # Persistence
    # ---------------------------

    def create_trade_position(
        self,
        watch_item: WatchItem,
        watch_list: WatchList,
        signal: IdentificationAgentOutput,
        rr_ratio: float
    ) -> int:

        identifier_output = signal.identifier

        trade_position = TradePosition(
            risk_reward_ratio=rr_ratio,
            confidence_score=identifier_output.confidence_score,
            watch_item_id=watch_item.id,
            watch_list_id=watch_list.id,
            strategy_id=identifier_output.strategy_id,
            reasoning=identifier_output.reasoning
        )

        with self.db_context.transaction() as cursor:
            trade_position_id = self.db.trade_position.create_trade_position(
                trade_position=trade_position, cursor=cursor
            )
            self.db.watch_item.lock_watch_item_by_id(
                id=watch_item.id, cursor=cursor
            )

        return trade_position_id

    # ---------------------------
    # Main Scan Loop
    # ---------------------------

    def scan(self):

        with self.db_context() as cursor:
            watch_lists = self.db.watch_list.find_all_watch_lists(cursor=cursor)

            for watch_list in watch_lists:

                available_slots = (
                    watch_list.max_trade_positions_limit
                    - watch_list.trade_positions_active
                )

                if available_slots <= 0:
                    continue

                strategies = self.db.strategy.find_all_strategies_by_watch_list_id(
                    watch_list_id=watch_list.id, cursor=cursor
                )

                watch_items = self.db.watch_item.find_all_non_active_watch_items_by_watch_list_id(
                    watch_list_id=watch_list.id, cursor=cursor
                )

                ranked_signals = self.scan_identification_signals(
                    watch_items=watch_items,
                    watch_list=watch_list,
                    strategies=strategies,
                )

                for (watch_item, identification_output), (_, rr_ratio) in ranked_signals:
                    trade_position_id = self.create_trade_position(
                        watch_item=watch_item,
                        watch_list=watch_list,
                        signal=identification_output,
                        rr_ratio=rr_ratio,
                    )

                    self.position_state_machine.process(trade_position_id)

    # ---------------------------
    # Agent Invocation
    # ---------------------------

    def run_identification_agent(
        self,
        watch_item: WatchItem,
        watch_list: WatchList,
        strategies: List[Strategy],
    ) -> IdentificationAgentOutput:

        state = self.state_builder.build_identification_agent_state(
            watch_item=watch_item,
            watch_list=watch_list,
            strategies=strategies,
        )

        output = self.identification_agent_workflow.invoke(state)
        validated_state = BaseAgentState.model_validate(output)

        return validated_state.output

    # ---------------------------
    # Signal Detection
    # ---------------------------

    def detect_identification_signal(
        self,
        watch_item: WatchItem,
        watch_list: WatchList,
        strategies: List[Strategy],
    ) -> Optional[Tuple[Tuple[WatchItem, IdentificationAgentOutput], Tuple[float, float]]]:

        identification_output = self.run_identification_agent(
            watch_item, watch_list, strategies
        )

        identifier = identification_output.identifier
        estimated_plan = identification_output.estimated

        if identifier is None:
            return None

        market_price = self.data_fetcher.get_realtime_price(
            watch_item.symbol,
            watch_item.exchange,
            watch_item.segment,
        )

        rr_ratio = calculate_rr_ratio(
            estimated_plan, market_price
        )

        confidence_score = identifier.confidence_score

        if (
            rr_ratio >= self.min_rr_ratio
            and confidence_score >= self.min_confidence_score
        ):
            return (
                (watch_item, identification_output),
                (confidence_score, rr_ratio),
            )

        return None

    # ---------------------------
    # Ranking
    # ---------------------------

    def scan_identification_signals(
        self,
        watch_items: List[WatchItem],
        watch_list: WatchList,
        strategies: List[Strategy],
    ) -> List[Tuple[Tuple[WatchItem, IdentificationAgentOutput], Tuple[float, float]]]:

        signals = []

        for item in watch_items:
            signal = self.detect_identification_signal(
                watch_item=item,
                watch_list=watch_list,
                strategies=strategies,
            )
            if signal:
                signals.append(signal)

        ranked = sorted(
            key=lambda s: (s[1][0], s[1][1]),
            reverse=True
        )  # Sort by RR ratio

        return ranked

    



            # --- Internal: Build agent state from data ---
    def _build_agent_state_for_position_identifier(self, watch_item: WatchItem,watch_list:WatchList,strategies:List[Strategy]) -> BaseAgentState:
        indicators = [
            IndicatorType.DONCHIAN, IndicatorType.RSI, IndicatorType.MACD, IndicatorType.ATR, IndicatorType.BOILLINGER,
            IndicatorType.ADX, IndicatorType.OBV, IndicatorType.EMA_10, IndicatorType.EMA_20, IndicatorType.EMA_50,
            IndicatorType.CMF, IndicatorType.STOCHASTIC,
        ]

        real_time_price = self.data_fetcher.get_realtime_price(watch_item.symbol, watch_item.exchange, watch_item.segment)
        primary_time_interval=watch_list.time_frames[TimeFrameLevel.PRIMARY]
        higher_time_interval=watch_list.time_frames[TimeFrameLevel.HIGHER]
        higher_time_frame_data = self.data_fetcher.get_candle_data(watch_item.symbol, watch_item.exchange, watch_item.segment,higher_time_interval, 52)
        primary_time_frame_data = self.data_fetcher.get_candle_data(watch_item.symbol, watch_item.exchange, watch_item.segment,primary_time_interval, 90)
        primary_time_frame_indicators_data = self.data_fetcher.get_indicators(watch_item.symbol, watch_item.exchange, watch_item.segment,indicators,primary_time_interval )

        return BaseAgentState(
            higher_time_frame_data=higher_time_frame_data,
            primary_time_frame_data=primary_time_frame_data,
            primary_time_frame_indicators_data=primary_time_frame_indicators_data,
            strategies=strategies,
            time_frames=watch_list.time_frames
        )

                


