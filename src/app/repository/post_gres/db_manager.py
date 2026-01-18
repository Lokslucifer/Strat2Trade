import psycopg2
from psycopg2 import pool
import os

from typing import Optional

from repository.base import DBManagerInterface
from errors.errors import DBError,ConfigurationError
from utils.logger import logger

class PostGresDBManager(DBManagerInterface):
    
    def __init__(self, conn_params: Optional[dict] = None):

        if conn_params is None:
            try:
                conn_params = {
                    "dbname": os.environ["TRADING_AGENT_DB"],
                    "user": os.environ["POSTGRES_USER"],
                    "password": os.environ["POSTGRES_PASSWORD"],
                    "host": os.environ["DB_HOST"],
                    "port": os.environ["DB_PORT"]
                }
                logger.info(conn_params)
                
            except Exception as e:
                raise ConfigurationError("Post Db manager",f"error in getting connection params(Check .env)-error:{e}")

        try:
            self.connection_pool =pool.ThreadedConnectionPool(
                minconn=1,
                maxconn=10,
                **conn_params
            )

        except psycopg2.Error as e:
            raise DBError("Post Gres DB Connection",f"Failed to connect to PostGres DB: {e}")
        
        
    def get_connection(self):
        """
        Gets New connection from pool
        """
        conn=self.connection_pool.getconn()
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        return conn,cursor
    
    
    def return_connection(self, conn):
        """Return the Connection back to the pool."""
        self.connection_pool.putconn(conn)
    
    
    def begin_transaction(self,conn,cursor):
        """
        Explicitly begin a transaction.
        """
        try:

            cursor.execute("BEGIN;")

        except psycopg2.Error as e:
            raise DBError(f"Failed to begin transaction: {e}")
        

    def commit_transaction(self, conn):
        """
        Commit the current transaction.
        """
        try:
            conn.commit()

        except psycopg2.Error as e:
            raise DBError(f"Failed to commit transaction: {e}")


    def rollback_transaction(self, conn):
        """
        Rollback the current transaction.
        """
        try:
            conn.rollback()
        except psycopg2.Error as e:
            raise DBError(f"Failed to rollback transaction: {e}")


