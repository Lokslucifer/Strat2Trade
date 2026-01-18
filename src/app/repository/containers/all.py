from repository.interfaces import (
    WatchListDBInterface,
    WatchItemDBInterface,
    DecisionRecordDBInterface,
    ActionRecordDBInterface,
    TradePositionDBInterface,
    NormalOrderDBInterface,
    OCOTriggerDBInterface,
    DiscretionaryOrderRequestDBInterface,
    StrategyDBInterface,
    SessionSnapshotDBInterface,
    ReservationDBInterface,
    ReservationLedgerDBInterface
    )

class AllDBContainer:
    def __init__(self,
            watch_list_db:WatchListDBInterface,
            watch_item_db:WatchItemDBInterface,
            trade_position_db:TradePositionDBInterface,
            decision_record_db:DecisionRecordDBInterface,
            action_record_db:ActionRecordDBInterface,
            normal_order_db:NormalOrderDBInterface,
            ocotrigger_db:OCOTriggerDBInterface,
            discretionary_order_request_db:DiscretionaryOrderRequestDBInterface,
            strategy_db:StrategyDBInterface,
            session_snapshot_db:SessionSnapshotDBInterface,
            reservation_db:ReservationDBInterface,
            reservation_ledger_db:ReservationLedgerDBInterface
            ):

        self.watch_list=watch_list_db
        self.watch_item=watch_item_db
        self.decision_record=decision_record_db
        self.action_record=action_record_db
        self.trade_position=trade_position_db
        self.normal_order=normal_order_db
        self.oco_trigger=ocotrigger_db
        self.discretionary_order_request=discretionary_order_request_db
        self.strategy=strategy_db
        self.session_snapshot=session_snapshot_db
        self.reservation=reservation_db
        self.reservation_ledger=reservation_ledger_db


__all__=["AllDBContainer"]