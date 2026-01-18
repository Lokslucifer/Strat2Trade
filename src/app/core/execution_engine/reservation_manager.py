from repository.containers import AllDBContainer
from repository.base import DBManagerInterface,UnitOfWork

from models.domain import CapitalPolicy,WatchList,Reservation,ReservationLedger
from config import CONFIG

from constants.agent import Intent
from constants.order import Side,OrderStatus

from typing import Any,List
import math

from errors.errors import InternalInvalidRequestError,OrderAlreadyExecuted,OrderLimitExceededError,InsufficientCapitalError
from dtos.persistence import UpdateReservationDTO,UpdateWatchListDTO,UpdateReservationLedgerDTO
from broker.interface import BrokerInterface
from errors.errors import *
from constants.agent import TradePositionState
from utils import to_minor,apply_floor_policy



class ReservationManager:
    def __init__(self, db_manager: DBManagerInterface, db: AllDBContainer, broker: BrokerInterface):
        self.db_manager = db_manager
        self.db = db
        self.broker = broker

    # ------------------------------
    # INTEGRITY
    # ------------------------------

    def _assert_integrity(self, reservation: Reservation) -> None:
        if (
            reservation.available_capital < 0
            or reservation.locked_capital < 0
            or reservation.committed_capital < 0
            or reservation.active_capital < 0
        ):
            raise InconsistentInternalStateError(
                "Reservation integrity",
                "Negative capital detected"
            )

        total = (
            reservation.available_capital
            + reservation.locked_capital
            + reservation.committed_capital
            + reservation.active_capital
        )

        if total != reservation.max_capital:
            raise InconsistentInternalStateError(
                "Reservation integrity",
                f"Capital mismatch: total={total}, expected={reservation.max_capital}"
            )
        

    # ==========================================================
    # SHARED ALLOCATION ENGINES (PURE MATH)
    # ==========================================================

    def _allocation_ratio_engine(
        self,
        current_watch_list: WatchList,
        all_watch_lists: List[WatchList],
        *,
        max_slots_field: str,
        active_slots_field: str,
    ) -> float:

        max_slots = getattr(current_watch_list, max_slots_field)
        active_slots = getattr(current_watch_list, active_slots_field)

        available_slots = max_slots - active_slots
        if available_slots <= 0:
            return 0.0

        def remaining_weight(wl: WatchList) -> float:
            max_s = getattr(wl, max_slots_field)
            active_s = getattr(wl, active_slots_field)

            if max_s <= 0:
                return 0.0

            remaining = max_s - active_s
            if remaining <= 0:
                return 0.0

            return wl.allocation_weight * (remaining / max_s)

        total_weight = sum(remaining_weight(wl) for wl in all_watch_lists)
        if total_weight <= 0:
            return 0.0

        current_weight = remaining_weight(current_watch_list)

        if current_weight <= 0:
            return 0.0

        return (current_weight / total_weight) / available_slots

    def _hard_limit_ratio_engine(
        self,
        current_watch_list: WatchList,
        all_watch_lists: List[WatchList],
        *,
        max_slots_field: str,
    ) -> float:

        max_slots = getattr(current_watch_list, max_slots_field)
        if max_slots <= 0:
            return 0.0

        valid = [
            wl for wl in all_watch_lists
            if wl.allocation_weight > 0 and getattr(wl, max_slots_field) > 0
        ]

        if not valid:
            return 0.0

        total_weight = sum(wl.allocation_weight for wl in valid)
        if total_weight <= 0:
            return 0.0

        current_weight = current_watch_list.allocation_weight
        if current_weight <= 0:
            return 0.0

        return (current_weight / total_weight) / max_slots

    # ==========================================================
    # INTENT WRAPPERS (ENTRY / ADD-ON)
    # ==========================================================

    def _entry_allocation_ratio_policy(self, wl, all_wls) -> float:
        return self._allocation_ratio_engine(
            wl, all_wls,
            max_slots_field="max_trade_positions_limit",
            active_slots_field="trade_positions_active",
        )

    def _entry_hard_limit_ratio_policy(self, wl, all_wls) -> float:
        return self._hard_limit_ratio_engine(
            wl, all_wls,
            max_slots_field="max_trade_positions_limit",
        )

    def _addon_allocation_ratio_policy(self, wl, all_wls) -> float:
        return self._allocation_ratio_engine(
            wl, all_wls,
            max_slots_field="max_addon_positions_limit",
            active_slots_field="addon_positions_active",
        )

    def _addon_hard_limit_ratio_policy(self, wl, all_wls) -> float:
        return self._hard_limit_ratio_engine(
            wl, all_wls,
            max_slots_field="max_addon_positions_limit",
        )

    # ==========================================================
    # CAPITAL SIZING (SHARED)
    # ==========================================================

    def _capital_size_policy(
        self,
        net_available_capital: int,
        current_watch_list: WatchList,
        all_watch_lists: List[WatchList],
        *,
        reserve_ratio: float,
        allocation_ratio_fn,
        hard_limit_ratio_fn,
    ) -> int:

        capital_policy = CapitalPolicy(**CONFIG["capital_policy"])
        hard_capital_limit = to_minor(capital_policy.hard_capital_limit)

        allocation_ratio = allocation_ratio_fn(current_watch_list, all_watch_lists)
        if allocation_ratio <= 0:
            return 0

        allocated = reserve_ratio * net_available_capital * allocation_ratio

        if capital_policy.enforce_limit:
            hard_ratio = hard_limit_ratio_fn(current_watch_list, all_watch_lists)
            hard_alloc = reserve_ratio * hard_capital_limit * hard_ratio
            allocated = min(allocated, hard_alloc)

        return apply_floor_policy(allocated)

    # ==========================================================
    # RESERVATION CREATION
    # ==========================================================

    def _create_reservation_for_entry(self, net_available_capital, trade_position_id, watch_list_id, uow):
        wl = self.db.watch_list.get_by_id_for_update(watch_list_id, uow)

        if wl.trade_positions_active >= wl.max_trade_positions_limit:
            raise OrderLimitExceededError("Reservation Manager", "Max trade positions reached")

        all_wls = self.db.watch_list.find_all_for_update(uow)

        allocated = self._capital_size_policy(
            net_available_capital,
            wl,
            all_wls,
            reserve_ratio=(1 - CapitalPolicy(**CONFIG["capital_policy"]).reserve_ratio),
            allocation_ratio_fn=self._entry_allocation_ratio_policy,
            hard_limit_ratio_fn=self._entry_hard_limit_ratio_policy,
        )

        if allocated <= 0:
            raise InsufficientCapitalError("Reservation Manager","Allocated capital is zero")

        reservation = Reservation(
            trade_position_id=trade_position_id,
            max_capital=allocated,
            available_capital=allocated,
        )

        self.db.reservation.create(reservation, uow)

        wl.trade_positions_active += 1
        self.db.watch_list.update_by_id_for_update(
            watch_list_id,
            UpdateWatchListDTO(trade_positions_active=wl.trade_positions_active),
            uow,
        )

        ledger = self.db.reservation_ledger.get_for_update(uow)
        self.db.reservation_ledger.update(
            UpdateReservationLedgerDTO(
                total_reserved_capital=ledger.total_reserved_capital + allocated
            ),
            uow,
        )

        return reservation

    def _create_reservation_for_add_on(self, net_available_capital, trade_position_id, watch_list_id, uow):
        wl = self.db.watch_list.get_by_id_for_update(watch_list_id, uow)

        if wl.addon_positions_active >= wl.max_addon_positions_limit:
            raise OrderLimitExceededError("Reservation Manager", "Max add-ons reached")

        all_wls = self.db.watch_list.find_all_for_update(uow)

        allocated = self._capital_size_policy(
            net_available_capital,
            wl,
            all_wls,
            reserve_ratio=CapitalPolicy(**CONFIG["capital_policy"]).reserve_ratio,
            allocation_ratio_fn=self._addon_allocation_ratio_policy,
            hard_limit_ratio_fn=self._addon_hard_limit_ratio_policy,
        )

        if allocated <= 0:
            raise InsufficientCapitalError("Reservation Manager","Allocated add-on capital is zero")

        reservation = Reservation(
            trade_position_id=trade_position_id,
            max_cap=allocated,
            reserve=allocated,
        )

        self.db.reservation.create(reservation, uow)

        wl.addon_positions_active += 1
        self.db.watch_list.update_by_id_for_update(
            watch_list_id,
            UpdateWatchListDTO(addon_positions_active=wl.addon_positions_active),
            uow,
        )

        ledger = self.db.reservation_ledger.get_for_update(uow)
        self.db.reservation_ledger.update(
            UpdateReservationLedgerDTO(
                total_reserved_capital=ledger.total_reserved_capital + allocated
            ),
            uow,
        )

        return reservation


    # ------------------------------
    # NET AVAILABLE CAPITAL
    # ------------------------------

    def _calculate_net_available_capital(
        self,
        broker_available_capital: int,
        total_reserved_capital: int,
    ) -> int:
        net = broker_available_capital - total_reserved_capital
        if net <= 0:
            raise InsufficientCapitalError(
                "Reservation Manager:Net available capital"
                f"Broker available={broker_available_capital}, reserved={total_reserved_capital}"
            )
        return net

    # ------------------------------
    # RESERVATION CREATION
    # ------------------------------

    def get_or_create_reservation(
        self,
        trade_position_id: int,
        uow: Any,
    ) -> Reservation:

        reservation = self.db.reservation.find_active_by_trade_position_id_for_update(
            trade_position_id=trade_position_id,
            uow=uow,
        )

        if reservation:
            return reservation

        trade_position = self.db.trade_position.get_by_id(
            id=trade_position_id,
            uow=uow,
        )

        ledger = self.db.reservation_ledger.get_for_update(uow=uow)
        broker_fund = self.broker.get_funds()

        net_available = self._calculate_net_available_capital(
            broker_available_capital=broker_fund.available_balance,
            total_reserved_capital=ledger.total_reserved_capital,
        )

        if trade_position.state == TradePositionState.START:
            reservation = self._create_reservation_for_entry(
                net_available_capital=net_available,
                trade_position_id=trade_position_id,
                watch_list_id=trade_position.watch_list_id,
                uow=uow,
            )

        elif trade_position.state == TradePositionState.MANAGEMENT:
            reservation = self._create_reservation_for_add_on(
                net_available_capital=net_available,
                trade_position_id=trade_position_id,
                watch_list_id=trade_position.watch_list_id,
                uow=uow,
            )

        else:
            raise InternalCrashError(
                "ReservationManager.get_or_create_reservation",
                f"Invalid trade position state: {trade_position.state}",
            )
        return reservation

    # ------------------------------
    # CAPITAL TRANSITIONS
    # ------------------------------

    def lock_capital(self, capital: int, trade_position_id: int, uow: Any) -> None:
        reservation = self.db.reservation.find_active_by_trade_position_id_for_update(
            trade_position_id=trade_position_id,
            uow=uow,
        )

        if capital <= 0 or capital > reservation.available_capital:
            raise InconsistentInternalStateError("Reservation Manager:Lock capital","Invalid lock amount")

        reservation.available_capital -= capital
        reservation.locked_capital += capital

        self._assert_integrity(reservation)

        self.db.reservation.update_reservation_by_id(
            id=reservation.id,
            data=UpdateReservationDTO(
                available_capital=reservation.available_capital,
                locked_capital=reservation.locked_capital,
            ),
            uow=uow,
        )

    def unlock_capital(self, capital: int, trade_position_id: int, uow: Any) -> None:
        reservation = self.db.reservation.find_active_by_trade_position_id_for_update(
            trade_position_id=trade_position_id,
            uow=uow,
        )

        if capital <= 0 or capital > reservation.locked_capital:
            raise InconsistentInternalStateError("Reservation Manager:UnLock capital","Invalid unlock amount")

        reservation.locked_capital -= capital
        reservation.available_capital += capital

        self._assert_integrity(reservation)

        self.db.reservation.update_reservation_by_id(
            id=reservation.id,
            data=UpdateReservationDTO(
                available_capital=reservation.available_capital,
                locked_capital=reservation.locked_capital,
            ),
            uow=uow,
        )

    def commit_capital(self, capital: int, trade_position_id: int, uow: Any) -> None:
        reservation = self.db.reservation.find_active_by_trade_position_id_for_update(
            trade_position_id=trade_position_id,
            uow=uow,
        )

        if capital <= 0 or capital > reservation.locked_capital:
            raise InconsistentInternalStateError("Reservation Manager:Commit capital","Invalid commit amount")

        ledger = self.db.reservation_ledger.get_for_update(uow=uow)

        reservation.locked_capital -= capital
        reservation.committed_capital += capital
        ledger.total_reserved_capital -= capital

        if ledger.total_reserved_capital < 0:
            raise InconsistentInternalStateError("Ledger underflow")

        self._assert_integrity(reservation)

        self.db.reservation.update_reservation_by_id(
            id=reservation.id,
            data=UpdateReservationDTO(
                locked_capital=reservation.locked_capital,
                committed_capital=reservation.committed_capital,
            ),
            uow=uow,
        )

        self.db.reservation_ledger.update(
            data=UpdateReservationLedgerDTO(
                total_reserved_capital=ledger.total_reserved_capital
            ),
            uow=uow,
        )

    def release_capital(self, capital: int, trade_position_id: int, uow: Any) -> None:
        reservation = self.db.reservation.find_active_by_trade_position_id_for_update(
            trade_position_id=trade_position_id,
            uow=uow,
        )

        if capital <= 0 or capital > reservation.committed_capital:
            raise InconsistentInternalStateError("Reservation Manager:Commit capital","Invalid commit amount")
    
        reservation.committed_capital -= capital
        reservation.available_capital+=capital
        # ledger.total_reserved_capital -= capital


        self._assert_integrity(reservation)

        self.db.reservation.update_reservation_by_id(
            id=reservation.id,
            data=UpdateReservationDTO(
                committed_capital=reservation.committed_capital,
                available_capital=reservation.available_capital
            ),
            uow=uow,
        )

    def move_committed_to_active(self, capital: int, trade_position_id: int, uow: Any) -> None:
        reservation = self.db.reservation.find_active_by_trade_position_id_for_update(
            trade_position_id=trade_position_id,
            uow=uow,
        )

        if capital <= 0 or capital > reservation.committed_capital:
            raise InconsistentInternalStateError("Reservation Manager:Active capital","Invalid active transfer amount")

        reservation.committed_capital -= capital
        reservation.active_capital += capital

        self._assert_integrity(reservation)

        self.db.reservation.update_reservation_by_id(
            id=reservation.id,
            data=UpdateReservationDTO(
                committed_capital=reservation.committed_capital,
                active_capital=reservation.active_capital,
            ),
            uow=uow,
        )

    # ------------------------------
    # DEACTIVATION
    # ------------------------------

    def deactivate_reservation(self, trade_position_id: int, uow: Any) -> None:
        reservation = self.db.reservation.find_active_by_trade_position_id_for_update(
            trade_position_id=trade_position_id,
            uow=uow,
        )

        if reservation.locked_capital != 0 or reservation.committed_capital != 0:
            raise InconsistentInternalStateError(
                "Reservation Manager:Deactivate Reservation",
                "Cannot deactivate reservation with pending capital"
            )

        ledger = self.db.reservation_ledger.get_for_update(uow=uow)
        ledger.total_reserved_capital -= reservation.available_capital

        if ledger.total_reserved_capital < 0:
            raise InconsistentInternalStateError(
                "Reservation Manager:Deactivate Reservation",
                "Ledger underflow")

        self._assert_integrity(reservation)

        self.db.reservation.update_reservation_by_id(
            id=reservation.id,
            data=UpdateReservationDTO(is_active=False),
            uow=uow,
        )

        self.db.reservation_ledger.update(
            data=UpdateReservationLedgerDTO(
                total_reserved_capital=ledger.total_reserved_capital
            ),
            uow=uow,
        )
