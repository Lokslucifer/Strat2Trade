from abc import ABC, abstractmethod
from typing import Any, Optional

from models.memory import (
    SessionSnapshot,
    NormalOrderSnapshot,
    TriggerSnapshot,
    DiscretionaryOrderRequestSnapshot,
)


class SessionSnapshotDBInterface(ABC):

    @abstractmethod
    def create_table(self, uow: Any) -> None:
        raise NotImplementedError

    @abstractmethod
    def create_session_snapshot(self, snapshot: SessionSnapshot, uow: Any) -> int:
        """Insert a new session snapshot and return its generated ID."""
        raise NotImplementedError
    


    @abstractmethod
    def get_snapshot_by_trade_position_and_session_id(self, trade_position_id: int, session_id: int, uow: Any) -> SessionSnapshot:
        """Fetch the snapshot for the given position + session."""
        raise NotImplementedError

    @abstractmethod
    def add_live_order_by_trade_position_and_session_id(
        self,
        trade_position_id: int,
        session_id: int,
        order_snapshot: NormalOrderSnapshot,
        uow: Any
    ):
        """Append a pending order to the snapshot."""
        raise NotImplementedError

    @abstractmethod
    def add_live_trigger_by_trade_position_and_session_id(
        self,
        trade_position_id: int,
        session_id: int,
        trigger_snapshot: TriggerSnapshot,
        uow: Any
    ) :
        """Append a pending trigger to the snapshot."""
        raise NotImplementedError

    @abstractmethod
    def add_live_discretionary_request_by_trade_position_and_session_id(
        self,
        trade_position_id: int,
        session_id: int,
        dr_snapshot: DiscretionaryOrderRequestSnapshot,
        uow: Any
    ):
        """Append a pending discretionary request to the snapshot."""
        raise NotImplementedError


__all__=["SessionSnapshotDBInterface"]