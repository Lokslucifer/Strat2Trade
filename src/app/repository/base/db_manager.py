from abc import ABC, abstractmethod
from typing import Tuple, Any

class DBManagerInterface(ABC):

    @abstractmethod
    def get_connection(self) -> Tuple[Any, Any]:
        """Return (conn, cursor) from the pool."""
        raise NotImplementedError
    
    @abstractmethod
    def return_connection(self, conn):
        """Return the connection to the pool."""
        raise NotImplementedError

    @abstractmethod
    def begin_transaction(self, conn, cursor):
        """Start a transactio on an existing connection."""
        raise NotImplementedError

    @abstractmethod
    def commit_transaction(self, conn):
        raise NotImplementedError

    @abstractmethod
    def rollback_transaction(self, conn):
        raise NotImplementedError
    
    @abstractmethod
    def execute_statement(self,stmt,params,cursor):
        raise NotImplementedError
    



