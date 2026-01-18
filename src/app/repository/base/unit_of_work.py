from repository.base.db_manager import DBManagerInterface
class UnitOfWork:
    def __init__(self, db_manager: DBManagerInterface):
        self.db_manager = db_manager
        self._conn = None
        self._cursor = None
        self._active = False

    def __enter__(self):
        self._conn, self._cursor = self.db_manager.get_connection()
        self.db_manager.begin_transaction(self._conn, self._cursor)
        self._active = True
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type:
                self.db_manager.rollback_transaction(self._conn)
            else:
                self.db_manager.commit_transaction(self._conn)
        finally:
            # HARD INVALIDATION
            self._active = False
            self._cursor = None
            self.db_manager.return_connection(self._conn)
            self._conn = None


