import math
from typing import Tuple, Optional

from errors.errors import (
    InsufficientCapitalError,
    InternalNonCrashError,
    InconsistentInternalStateError,
    ConfigurationError,
    InternalCrashError,
)
from dtos.broker import BrokerHoldingInfo
from models.domain import WatchList, OCOTrigger
from config import CONFIG
from utils.currency import apply_ceil_policy, apply_floor_policy, to_minor
from constants.agent import ScaleIn, ScaleOut
from models.memory import   PlaceNormalOrder
from constants.agent import Intent
from constants.order import OrderType
from constants.market import ExposureSide


# ================================
# CONFIG CONSTANTS
# ================================

CONSTANT_TRANSACTION_COST = to_minor(CONFIG["cost_model"]["transaction"]["fixed"])
BUFFER_PCT = CONFIG["cost_model"]["buffer_pct"]
SLIPPAGE_PCT = CONFIG["cost_model"]["slippage_pct"]
LONG_MARGIN_PCT = CONFIG["cost_model"]["long_margin_pct"]
SHORT_MARGIN_PCT = CONFIG["cost_model"]["short_margin_pct"]

SCALE_OUT_ACTIVE = CONFIG["positioning"]["scale_out"]["active"]
SCALE_OUT_STRATEGY = CONFIG["positioning"]["scale_out"]["method"]["name"]
SCALE_OUT_STRATEGY_PARAMS = CONFIG["positioning"]["scale_out"]["method"]["params"]

SCALE_IN_ACTIVE = CONFIG["positioning"]["scale_in"]["active"]
SCALE_IN_STRATEGY = CONFIG["positioning"]["scale_in"]["method"]["name"]
SCALE_IN_STRATEGY_PARAMS = CONFIG["positioning"]["scale_in"]["method"]["params"]


# ================================
# Helper Functions
# ================================

def calculate_slipped_execution_price(
    market_price: int,
    exposure_side: ExposureSide,
    intent: Intent,
    order_type: OrderType,
    limit_price: Optional[int],
    stop_price: Optional[int],
) -> int:
    entry_price = (
        limit_price
        if order_type in (OrderType.LIMIT, OrderType.STOP_LIMIT)
        else market_price
    )

    slip = SLIPPAGE_PCT / 100

    if exposure_side == ExposureSide.LONG:
        slipped = entry_price * (1 + slip if intent in (Intent.ENTER, Intent.SCALE_IN) else 1 - slip)
    else:
        slipped = entry_price * (1 - slip if intent in (Intent.ENTER, Intent.SCALE_IN) else 1 + slip)

    return apply_ceil_policy(slipped)


def adjust_quantity_with_extra_pct(
    entry_price: int,
    quantity: int,
    available_capital: int,
    pct: int,
) -> tuple[int,int, int]:

    buffered_price = apply_ceil_policy(entry_price * (1 + pct / 100))
    if buffered_price <= 0:
        return 0, 0

    max_qty = available_capital // buffered_price
    if max_qty <= 0:
        return 0, 0

    final_qty = min(quantity, max_qty)
    return buffered_price,final_qty, final_qty * buffered_price


# ================================
# Position Calculator
# ================================

class PositionCalculator:

    @staticmethod
    def _enter_policy(
        market_price: int,
        available_capital: int,
        order_request: PlaceNormalOrder,
        exposure_side: ExposureSide,
        watch_list: WatchList,
        exit_trigger: OCOTrigger,
    ) -> Tuple[int, int]:

        if not (0 < watch_list.risk_per_trade <= 100):
            raise InconsistentInternalStateError(
                "PositionCalculator", "Invalid risk_per_trade"
            )

        entry_price = calculate_slipped_execution_price(
            market_price,
            exposure_side,
            order_request.intent,
            order_request.order_type,
            order_request.limit_price,
            order_request.stop_price,
        )

        stop_loss = exit_trigger.stop_loss

        risk_per_share = (
            entry_price - stop_loss
            if exposure_side == ExposureSide.LONG
            else stop_loss - entry_price
        )

        if risk_per_share <= 0:
            raise InternalNonCrashError(
                "PositionCalculator:ENTER", "Invalid stop-loss placement"
            )

        risk_amount = apply_floor_policy(
            available_capital * (watch_list.risk_per_trade / 100)
        )

        qty = min(
            risk_amount // risk_per_share,
            available_capital // entry_price,
        )

        if qty <= 0:
            return 0,0
            # raise InternalInsufficientAvailableCapitalError(
            #     "PositionCalculator:ENTER", "Insufficient capital"
            # )

        margin_pct = LONG_MARGIN_PCT if exposure_side == ExposureSide.LONG else SHORT_MARGIN_PCT
        entry_price, qty, cost = adjust_quantity_with_extra_pct(entry_price, qty, available_capital, margin_pct)
        entry_price, qty, cost = adjust_quantity_with_extra_pct(entry_price, qty, available_capital, BUFFER_PCT)

        if qty <= 0:
            return 0,0
            # raise InternalInsufficientAvailableCapitalError(
            #     "PositionCalculator:ENTER", "Capital exhausted after buffer"
            # )

        return qty, cost

    # ------------------------------
    # SCALE IN
    # ------------------------------

    @staticmethod
    def _scale_in_pyramiding_policy(
        market_price: int,
        available_capital: int,
        order_request: PlaceNormalOrder,
        exposure_side:ExposureSide,
        exit_trigger: Optional[OCOTrigger],
        holding: Optional[BrokerHoldingInfo] = None

    ) -> tuple[int, int]:

        
        if holding is None:
            raise InternalNonCrashError(
                "PositionManager:ScaleIn-Pyramiding",
                "No holdings found:Needed"
            )
        
        if exit_trigger is None:
            raise InternalNonCrashError(
                "PositionManager:ScaleIn-Pyramiding",
                "No Exit trigger Found:Needed"
            )


        
        unrealised_pnl = (
            (holding.market_price - holding.avg_entry_price) * holding.quantity
            if exposure_side == ExposureSide.LONG
            else (holding.avg_entry_price - holding.market_price) * holding.quantity
        )

        if unrealised_pnl <= 0:
            raise InternalNonCrashError("Position Calculator:Scalein Policy","No unrealised profit for pyramiding")

        entry_price = calculate_slipped_execution_price(
            market_price,
            exposure_side,
            order_request.intent,
            order_request.order_type,
            order_request.limit_price,
            order_request.stop_price,
        )

        stop_loss = exit_trigger.stop_loss
        risk_per_share = abs(entry_price - stop_loss)

        qty = min(
            unrealised_pnl // risk_per_share,
            available_capital // entry_price,
        )

        if qty <= 0:
            return 0,0

        margin_pct = LONG_MARGIN_PCT if exposure_side == ExposureSide.LONG else SHORT_MARGIN_PCT
        qty, cost = adjust_quantity_with_extra_pct(entry_price, qty, available_capital, margin_pct)
        qty, cost = adjust_quantity_with_extra_pct(entry_price, qty, available_capital, BUFFER_PCT)

        return qty, cost

    @staticmethod
    def _scale_in_policy(
        market_price: int,
        available_capital: int,
        order_request: PlaceNormalOrder,
        exposure_side: ExposureSide,
        exit_trigger: Optional[OCOTrigger],
        holding: Optional[BrokerHoldingInfo],
    ) -> Tuple[int, int]:

        if not SCALE_IN_ACTIVE:
            raise InternalNonCrashError("Position Calculator:Scalein Policy","ScaleIn disabled by config")

        if SCALE_IN_STRATEGY == ScaleIn.PYRAMIDING:
            return PositionCalculator._scale_in_pyramiding_policy(
                market_price=market_price,
                available_capital=available_capital,
                order_request=order_request,
                exposure_side=exposure_side,
                exit_trigger=exit_trigger,
                holding=holding
            )
        
        raise InternalNonCrashError("Position Calculator:Scalein Policy","Unsupported ScaleIn strategy")



    # ------------------------------
    # SCALE OUT / EXIT
    # ------------------------------

    @staticmethod
    def _scale_out_partial_exit_policy(
        market_price:int,
        order_request: PlaceNormalOrder,
        exposure_side:ExposureSide,
        exit_trigger: Optional[OCOTrigger],
        holding: Optional[BrokerHoldingInfo],
        exit_fraction:float,
        threshold_pnl_pct: float,
    ) -> Tuple[int,int]:
        
        """Take-profit logic: decide partial vs full exit."""

                
        if exit_trigger is None:
            raise InternalNonCrashError("Position calculator:Scale out Partial exit",
                                        "Exit Partial Policy Need Active Exit trigger to calculate exit position")
        
        exit_price = calculate_slipped_execution_price(
            market_price=market_price,
            exposure_side=exposure_side,
            intent=order_request.intent,
            prder_type=order_request.order_type,
            limit_price=order_request.limit_price,
            stop_price=order_request.stop_price
            
        )

        if(exit_fraction<=0 or exit_fraction>1):
            raise ConfigurationError(
                    "Config Yaml Validation",
                    f"Scale Partial-Exit fraction is invalid:{exit_fraction}"
            )


    

        quantity = holding.quantity
        if quantity <= 0:
            raise InternalNonCrashError(
                "PositionManager:ScaleOut-Partial",
                "No available quantity to sell"
            )

        target = exit_trigger.take_profit
        avg_price = holding.avg_entry_price

        # Split the position
        sell_qty =math.ceil(quantity*exit_fraction)
        keep_qty = quantity - sell_qty

        if exposure_side==ExposureSide.LONG:
            expected_gain = max(target - exit_price, 0) * keep_qty - CONSTANT_TRANSACTION_COST
        else:
            expected_gain = max(exit_price - target, 0) * keep_qty - CONSTANT_TRANSACTION_COST


        pnl_pct = (
            (expected_gain / (avg_price * keep_qty))*100
            if keep_qty > 0 else 0
        )

        # If gain is meaningful, keep half; else exit fully
        qty=sell_qty if pnl_pct > threshold_pnl_pct else quantity
        return qty,0

    @staticmethod
    def _full_exit_policy(holding: Optional[BrokerHoldingInfo]) -> Tuple[int, int]:
        if holding is None or holding.quantity <= 0:
            raise InternalNonCrashError("Nothing to exit")
        return holding.quantity, 0

    @staticmethod
    def _scale_out_policy(
        market_price: int,
        order_request: PlaceNormalOrder,
        exposure_side: ExposureSide,
        exit_trigger: OCOTrigger,
        holding: BrokerHoldingInfo,
    ) -> Tuple[int, int]:

        if not SCALE_OUT_ACTIVE:
            raise InternalNonCrashError("ScaleOut disabled by config")

        if SCALE_OUT_STRATEGY == ScaleOut.PARTIAL:
            PositionCalculator._scale_out_partial_exit_policy(
                market_price=market_price,
                order_request=order_request,
                exposure_side=exposure_side,
                exit_trigger=exit_trigger,
                holding=holding,
                **SCALE_OUT_STRATEGY_PARAMS
            )

        
        
        raise InternalNonCrashError(
            "PositionManager:ScaleOut",
            f"Unsupported ScaleOut strategy-{SCALE_IN_STRATEGY}")

    # ------------------------------
    # PUBLIC API
    # ------------------------------

    @staticmethod
    def calculate_position_size(
        market_price: int,
        available_capital: int,
        order_request: PlaceNormalOrder,
        exposure_side: ExposureSide,
        watch_list: WatchList,
        exit_trigger: Optional[OCOTrigger],
        holding: Optional[BrokerHoldingInfo],
    ) -> Tuple[int, int]:

        if order_request.intent == Intent.ENTER:
            return PositionCalculator._enter_policy(
                market_price,
                available_capital,
                order_request,
                exposure_side,
                watch_list,
                exit_trigger,
            )

        if order_request.intent == Intent.SCALE_IN:
            return PositionCalculator._scale_in_policy(
                market_price,
                available_capital,
                order_request,
                exposure_side,
                exit_trigger,
                holding,
            )

        if order_request.intent == Intent.SCALE_OUT:
            return PositionCalculator._scale_out_policy(
                market_price,
                order_request,
                exposure_side,
                exit_trigger,
                holding,
            )

        if order_request.intent == Intent.EXIT:
            return PositionCalculator._full_exit_policy(holding)

        raise InternalCrashError("Position Calculator",f"Invalid order intent-{order_request.intent}")
