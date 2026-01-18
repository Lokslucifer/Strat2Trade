from models.llm_state import *
from repository.containers import AllDBContainer
from repository.base import DBContext
from models.memory import *
from models.domain import TradePosition
from constants.llm_engine import ModuleName
from constants.agent import TradePositionState
from typing import Tuple,List
from  errors.errors import InconsistentInternalStateError



from typing import Tuple, List

class DecisionToActionInterpreter:
    def __init__(
        self,
        db_context: DBContext,
        db: AllDBContainer,
    ):
        self.db_context = db_context
        self.db = db


    

    def interpret_entry_agent_output(
        self,
        trade_position: TradePosition,
        output: EntryAgentOutput,
    ) -> List[int]:

        strategy_status = output.strategy_status
        actions = output.actions

        strategy_status_inference = AIInference(
            module_name=ModuleName.STRATEGY_INTEGRITY_CHECKER,
            inference=f"strategy_status_intact:{strategy_status.is_intact}",
            reasoning=strategy_status.reasoning,
        )

        # ---------- STRATEGY BROKEN → EXIT ----------
        if not strategy_status.is_intact:
            exit_request = TransitionStateRequest(state=TradePositionState.EXIT)
            exit_decision = AIDecision(inferences=[strategy_status_inference])

            exit_decision_record = DecisionRecord(
                source=Actor.AI,
                decision_info=exit_decision,
            )

            with self.db_context.transaction() as cursor:
                decision_id = self.db.decision_record.create_decision(
                    decision_record=exit_decision_record,
                    cursor=cursor,
                )

                action_id = self.db.action_record.create_action(
                    action_record=ActionRecord(
                        trade_position_id=trade_position.id,
                        request=exit_request,
                        created_session_id=trade_position.session_id,
                        decision_record_id=decision_id,
                    ),
                    cursor=cursor,
                )

            return [action_id]

        if actions is None:
            raise ValueError("EntryAgentOutput.actions cannot be None")

        entry_action = actions.entry
        risk_action = actions.risk

        executable_action_ids: List[int] = []
        requests: List[Tuple[ActionRequest, int]] = []

        #Always Risk Action First

        # ---------- RISK : DO NOTHING ----------
        if isinstance(risk_action, DoNothingAction):
            inference = AIInference(
                module_name=ModuleName.RISK_AGENT,
                inference="Do Nothing",
                reasoning=risk_action.reasoning,
            )

            with self.db_context.transaction() as cursor:
                decision_id = self.db.decision_record.create_decision(
                    DecisionRecord(
                        source=Actor.AI,
                        decision_info=AIDecision(inferences=[strategy_status_inference,inference]),
                    ),
                    cursor,
                )

            requests.append((DoNothingRequest(target=Intent.RISK), decision_id))

        # ---------- RISK : UPDATE / PLACE ----------
        if isinstance(risk_action, RiskAction):
            with self.db_context.transaction() as cursor:
                active_trigger = self.db.trigger.find_one_active_trigger_by_trade_position_id(
                    trade_position.id, cursor
                )

            risk_plan = risk_action.risk_plan

            decision = AIDecision(inferences=[
                strategy_status_inference,
                AIInference(
                    module_name=ModuleName.RISK_AGENT,
                    inference="Risk",
                    reasoning=risk_action.reasoning,
                ),
                AIInference(
                    module_name=ModuleName.RISK_AGENT,
                    inference=f"SL-{risk_plan.stop_loss} TP-{risk_plan.take_profit}",
                    reasoning=risk_plan.reasoning,
                )
            ])

            with self.db_context.transaction() as cursor:
                decision_id = self.db.decision_record.create_decision(
                    DecisionRecord(source=Actor.AI, decision_info=decision),
                    cursor,
                )

            if active_trigger:
                requests.append((
                    UpdateTrigger(
                        id=active_trigger.id,
                        stop_loss=risk_plan.stop_loss,
                        take_profit=risk_plan.take_profit,
                    ),
                    decision_id,
                ))
            else:
                requests.append((
                    PlaceTrigger(
                        stop_loss=risk_plan.stop_loss,
                        take_profit=risk_plan.take_profit,
                    ),
                    decision_id,
                ))

        # ---------- FINAL ACTION CREATION ----------
        with self.db_context.transaction() as cursor:
            for req, decision_id in requests:
                action_id = self.db.action_record.create_action(
                    ActionRecord(
                        request=req,
                        trade_position_id=trade_position.id,
                        created_session_id=trade_position.session_id,
                        decision_record_id=decision_id,
                    ),
                    cursor,
                )
                executable_action_ids.append(action_id)

        # ---------- ENTRY : DO NOTHING ----------
        if isinstance(entry_action, DoNothingAction):
            decision_record = DecisionRecord(
                source=Actor.AI,
                decision_info=AIDecision(inferences=[
                    strategy_status_inference,
                    AIInference(
                    module_name=ModuleName.ENTRY_AGENT,
                    inference="Do Nothing",
                    reasoning=entry_action.reasoning,
                )
                ]),
            )

            with self.db_context.transaction() as cursor:
                decision_id = self.db.decision_record.create_decision(
                    decision_record=decision_record,
                    cursor=cursor,
                )

            requests.append((DoNothingRequest(target=Intent.ENTER), decision_id))

        # ---------- ENTRY : PLACE / UPDATE ----------
        if isinstance(entry_action, EntryAction):
            with self.db_context.transaction() as cursor:
                active_order = self.db.normal_order.find_one_active_order_by_trade_position_id(
                    trade_position.id, cursor
                )
                active_dr = self.db.discretionary_order_request.find_one_active_discretionary_request_by_trade_position_id(
                    trade_position.id, cursor
                )

            entry_plan = entry_action.order_plan

            decision = AIDecision(inferences=[
                strategy_status_inference,
                AIInference(
                    module_name=ModuleName.ENTRY_AGENT,
                    inference="Enter",
                    reasoning=entry_action.reasoning,
                ),
                AIInference(
                    module_name=ModuleName.ENTRY_AGENT,
                    inference=f"Side-{entry_plan.side} Details-{entry_plan.order_details.model_dump()}",
                    reasoning=entry_plan.reasoning,
                )
            ])

            with self.db_context.transaction() as cursor:
                decision_id = self.db.decision_record.create_decision(
                    DecisionRecord(source=Actor.AI, decision_info=decision),
                    cursor,
                )

            details = entry_plan.order_details

            if isinstance(details, OrderParams):
                if active_dr:
                    requests.append(
                        (CancelDiscretionaryOrderRequest(id=active_dr.id), decision_id)
                    )

                if active_order:
                    if active_order.side!=entry_plan.side:
                        raise InconsistentInternalStateError("Decision Interpreter-entry_agent_output",f"Conflicting Order Sides-Exisiting Order Side-{active_order.side} New Request Side-{entry_plan.side}")
                    
                    requests.append((
                        UpdateNormalOrder(
                            id=active_order.id,
                            order_type=details.order_type,
                            limit_price=details.limit_price,
                            stop_price=details.stop_price,
                        ),
                        decision_id,
                    ))
                else:
                    requests.append((
                        PlaceNormalOrder(
                            side=entry_plan.side,
                            order_type=details.order_type,
                            limit_price=details.limit_price,
                            stop_price=details.stop_price,
                            intent=entry_action.intent,
                        ),
                        decision_id,
                    ))

            elif isinstance(details, DiscretionaryOrderRequestParams):
                if active_order:
                    requests.append(
                        (CancelNormalOrder(id=active_order.id), decision_id)
                    )

                if active_dr:
                    requests.append((
                        UpdateDiscretionaryOrderRequest(
                            id=active_dr.id,
                            instruction=details.instruction,
                        ),
                        decision_id,
                    ))
                else:
                    requests.append((
                        PlaceDiscretionaryOrderRequest(
                            side=entry_plan.side,
                            intent=entry_action.intent,
                            instruction=details.instruction,
                        ),
                        decision_id,
                    ))



        return executable_action_ids
    
    def interpret_management_agent_output(
        self,
        trade_position: TradePosition,
        output:ManagementAgentOutput,
    ) -> List[int]:

        strategy_status = output.strategy_status
        actions = output.actions

        strategy_status_inference = AIInference(
            module_name=ModuleName.STRATEGY_INTEGRITY_CHECKER,
            inference=f"strategy_status_intact:{strategy_status.is_intact}",
            reasoning=strategy_status.reasoning,
        )

        # ---------- STRATEGY BROKEN → EXIT ----------
        if not strategy_status.is_intact:
            exit_request = TransitionStateRequest(state=TradePositionState.EXIT)
            exit_decision = AIDecision(inferences=[strategy_status_inference])

            exit_decision_record = DecisionRecord(
                source=Actor.AI,
                decision_info=exit_decision,
            )

            with self.db_context.transaction() as cursor:
                decision_id = self.db.decision_record.create_decision(
                    decision_record=exit_decision_record,
                    cursor=cursor,
                )

                action_id = self.db.action_record.create_action(
                    action_record=ActionRecord(
                        trade_position_id=trade_position.id,
                        request=exit_request,
                        created_session_id=trade_position.session_id,
                        decision_record_id=decision_id,
                    ),
                    cursor=cursor,
                )

            return [action_id]

        if actions is None:
            raise ValueError("EntryAgentOutput.actions cannot be None")

        position_action = actions.position
        risk_action = actions.risk

        executable_action_ids: List[int] = []
        requests: List[Tuple[ActionRequest, int]] = []

        #Risk Action should be executed first

        # ---------- RISK : DO NOTHING ----------
        if isinstance(risk_action, DoNothingAction):
            inference = AIInference(
                module_name=ModuleName.RISK_AGENT,
                inference="Do Nothing",
                reasoning=risk_action.reasoning,
            )

            with self.db_context.transaction() as cursor:
                decision_id = self.db.decision_record.create_decision(
                    DecisionRecord(
                        source=Actor.AI,
                        decision_info=AIDecision(inferences=[strategy_status_inference,inference]),
                    ),
                    cursor,
                )

            requests.append((DoNothingRequest(target=Intent.RISK), decision_id))

        # ---------- RISK : UPDATE / PLACE ----------
        if isinstance(risk_action, RiskAction):
            with self.db_context.transaction() as cursor:
                active_trigger = self.db.trigger.find_one_active_trigger_by_trade_position_id(
                    trade_position.id, cursor
                )

            risk_plan = risk_action.risk_plan

            decision = AIDecision(inferences=[
                strategy_status_inference,
                AIInference(
                    module_name=ModuleName.RISK_AGENT,
                    inference="Risk",
                    reasoning=risk_action.reasoning,
                ),
                AIInference(
                    module_name=ModuleName.RISK_AGENT,
                    inference=f"SL-{risk_plan.stop_loss} TP-{risk_plan.take_profit}",
                    reasoning=risk_plan.reasoning,
                )
            ])

            with self.db_context.transaction() as cursor:
                decision_id = self.db.decision_record.create_decision(
                    DecisionRecord(source=Actor.AI, decision_info=decision),
                    cursor,
                )

            if active_trigger:
                requests.append((
                    UpdateTrigger(
                        id=active_trigger.id,
                        stop_loss=risk_plan.stop_loss,
                        take_profit=risk_plan.take_profit,
                    ),
                    decision_id,
                ))
            else:
                requests.append((
                    PlaceTrigger(
                        stop_loss=risk_plan.stop_loss,
                        take_profit=risk_plan.take_profit,
                    ),
                    decision_id,
                ))


        # ---------- ENTRY : DO NOTHING ----------
        if isinstance(position_action, DoNothingAction):
            decision_record = DecisionRecord(
                source=Actor.AI,
                decision_info=AIDecision(inferences=[
                    strategy_status_inference,
                    AIInference(
                    module_name=ModuleName.ENTRY_AGENT,
                    inference="Do Nothing",
                    reasoning=position_action.reasoning,
                )
                ]),
            )

            with self.db_context.transaction() as cursor:
                decision_id = self.db.decision_record.create_decision(
                    decision_record=decision_record,
                    cursor=cursor,
                )

            requests.append((DoNothingRequest(target=Intent.ENTER), decision_id))

        # ---------- ENTRY : PLACE / UPDATE ----------
        if isinstance(position_action, PositionAction):
            with self.db_context.transaction() as cursor:
                active_order = self.db.normal_order.find_one_active_order_by_trade_position_id(
                    trade_position.id, cursor
                )
                active_dr = self.db.discretionary_order_request.find_one_active_discretionary_request_by_trade_position_id(
                    trade_position.id, cursor
                )

            position_plan = position_action.order_plan

            decision = AIDecision(inferences=[
                strategy_status_inference,
                AIInference(
                    module_name=ModuleName.MANAGEMENT_AGENT,
                    inference="Position",
                    reasoning=position_action.reasoning,
                ),
                AIInference(
                    module_name=ModuleName.MANAGEMENT_AGENT,
                    inference=f"Side-{position_plan.side} Details-{position_plan.order_details.model_dump()}",
                    reasoning=position_plan.reasoning,
                )
            ])

            with self.db_context.transaction() as cursor:
                decision_id = self.db.decision_record.create_decision(
                    DecisionRecord(source=Actor.AI, decision_info=decision),
                    cursor,
                )

            details = position_plan.order_details
            #There can two side can happen

            if isinstance(details, OrderParams):
                if active_dr:
                    requests.append(
                        (CancelDiscretionaryOrderRequest(id=active_dr.id), decision_id)
                    )

                if active_order and active_order.side==position_plan.side:
                    requests.append((
                        UpdateNormalOrder(
                            id=active_order.id,
                            order_type=details.order_type,
                            limit_price=details.limit_price,
                            stop_price=details.stop_price,
                        ),
                        decision_id,
                    ))
                else:
                    if(active_order.side):
                        requests.append(CancelNormalOrder(id=active_order))

                    requests.append((
                        PlaceNormalOrder(
                            side=position_plan.side,
                            order_type=details.order_type,
                            limit_price=details.limit_price,
                            stop_price=details.stop_price,
                            intent=position_action.intent,
                        ),
                        decision_id,
                    ))

            elif isinstance(details, DiscretionaryOrderRequestParams):
                if active_order:
                    requests.append(
                        (CancelNormalOrder(id=active_order.id), decision_id)
                    )

                if active_dr and active_dr.side==position_plan.side:
                    requests.append((
                        UpdateDiscretionaryOrderRequest(
                            id=active_dr.id,
                            instruction=details.instruction,
                        ),
                        decision_id,
                    ))
                else:
                    if active_dr:
                        requests.append(CancelDiscretionaryOrderRequest(id=active_dr.id))
                    requests.append((
                        PlaceDiscretionaryOrderRequest(
                            side=position_plan.side,
                            intent=position_action.intent,
                            instruction=details.instruction,
                        ),
                        decision_id,
                    ))

 
        # ---------- FINAL ACTION CREATION ----------
        with self.db_context.transaction() as cursor:
            for req, decision_id in requests:
                action_id = self.db.action_record.create_action(
                    ActionRecord(
                        request=req,
                        trade_position_id=trade_position.id,
                        created_session_id=trade_position.session_id,
                        decision_record_id=decision_id,
                    ),
                    cursor,
                )
                executable_action_ids.append(action_id)

        return executable_action_ids


                    
                        
                   
            
            
        
        



            
 



