
    




    # #Adding new placed request to session snapshot
    # def _add_live_order_to_session_snapshot(
    #     self,
    #     trade_position:TradePosition,
    #     order:NormalOrder,
    #     cursor:Any
    # ):
    #     """
    #     Creates a pending order snapshot and appends it to the current session snapshot.
    #     """

    #     # 1. Fetch broker-side state for the order
    #     real_order = self.broker.get_order_info_by_id(order_id=order.broker_transaction_id)


    #     # 3. Build combined order snapshot (local + broker)
    #     order_snapshot = NormalOrderSnapshot(
    #         local_state=order,
    #         broker_state=real_order
    #     )

    #     # 4. Append to snapshot inside DB (atomic JSONB append)
    #     self.db.session_snapshot.add_live_order_by_trade_position_and_session_id(
    #         trade_position_id=trade_position.id,
    #         session_id=trade_position.session_id,
    #         order_snapshot=order_snapshot,
    #         cursor=cursor
    #     )

    #     return order_snapshot

    # def _add_live_discretionary_request_to_session_snapshot(
    #     self,
    #     trade_position:TradePosition,
    #     discretionary_request:DiscretionaryOrderRequest,
    #     cursor:Any
    # ):
    #     """
    #     Creates a pending order snapshot and appends it to the current session snapshot.
    #     """



    #     # 3. Build combined order snapshot (local + broker)
    #     discretionary_request_snapshot =DiscretionaryOrderRequestSnapshot(
    #         local_state=discretionary_request
    #     )

    #     # 4. Append to snapshot inside DB (atomic JSONB append)
    #     self.db.session_snapshot.add_live_discretionary_request_by_trade_position_and_session_id(
    #         trade_position_id=trade_position.id,
    #         session_id=trade_position.session_id,
    #         dr_snapshot=discretionary_request_snapshot,
    #         cursor=cursor
    #     )

    #     return discretionary_request_snapshot
    

    #     #Adding new placed request to session snapshot
    
    # def _add_live_trigger_to_session_snapshot(
    #     self,
    #     trade_position:TradePosition,
    #     trigger:Trigger,
    #     cursor:Any
    # ):
    #     """
    #     Creates a pending order snapshot and appends it to the current session snapshot.
    #     """
    #     real_trigger=None
    #     if trigger.broker_transaction_id is not None:
    #         # 1. Fetch broker-side state for the order
    #         real_trigger = self.broker.get_trigger_info_by_id(trigger_id=trigger.broker_transaction_id)


    #     # 3. Build combined order snapshot (local + broker)
    #     trigger_snapshot = NormalOrderSnapshot(
    #         local_state=trigger,
    #         broker_state=real_trigger
    #     )

    #     # 4. Append to snapshot inside DB (atomic JSONB append)
    #     self.db.session_snapshot.add_live_trigger_by_trade_position_and_session_id(
    #         trade_position_id=trade_position.id,
    #         session_id=trade_position.session_id,
    #         trigger_snapshot=trigger_snapshot,
    #         cursor=cursor
    #     )

    #     return trigger_snapshot
    # ----------------------------------------------------------------------