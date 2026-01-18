from contextlib import contextmanager
from repository.base.db_manager import DBManagerInterface

class DBContext:
    def __init__(self, db_manager: DBManagerInterface):
        self.db_manager = db_manager
   
    @contextmanager
    def transaction(self):
        """
        Clean and safe transaction context manager.
        Always returns exactly one connection+cursor.
        """
        conn, cursor = self.db_manager.get_connection()

        try:
            self.db_manager.begin_transaction(conn, cursor)
            yield cursor
            self.db_manager.commit_transaction(conn)

        except Exception:
            self.db_manager.rollback_transaction(conn)
            raise

        finally:
            self.db_manager.return_connection(conn)



