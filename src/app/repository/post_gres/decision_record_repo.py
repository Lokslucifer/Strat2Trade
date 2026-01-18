import json
from typing import Any, Optional
from psycopg2.extras import RealDictCursor

from models.memory.decision import (
    DecisionRecord,
    AIDecision,
    AIInference,
    ExternalDecision,
)
from constants.agent import DecisionSource
from repository.interfaces import DecisionRecordDBInterface
from errors.errors import DBError
from utils.logger import logger


class PostgresDecisionRecordDB(DecisionRecordDBInterface):

    def __init__(self,cursor):
        self.create_table(cursor=cursor)

    def _serialize_decision_info(self, decision_info):
        """
        Convert AIDecision or ExternalDecision into JSON serializable dict.
        """
        if isinstance(decision_info, AIDecision):
            return {
                "type": "AI",
                "inferences": [
                    {
                        "module_name": inf.module_name.value,
                        "inference": inf.inference,
                        "reasoning": inf.reasoning,
                    }
                    for inf in decision_info.inferences
                ],
            }

        if isinstance(decision_info, ExternalDecision):
            return {
                "type": "EXTERNAL",
                "reasoning": decision_info.reasoning,
            }

        raise DBError(f"Unsupported Decision Info Type: {type(decision_info)}")

    def _deserialize_decision_info(self, data: dict):
        """
        Convert JSON dict back into AIDecision or ExternalDecision object.
        """
        dtype = data.get("type")

        if dtype == "AI":
            inferences = []
            for inf in data["inferences"]:
                inferences.append(
                    AIInference(
                        module_name=inf["module_name"],
                        inference=inf["inference"],
                        reasoning=inf["reasoning"],
                    )
                )
            return AIDecision(inferences=inferences)

        elif dtype == "EXTERNAL":
            return ExternalDecision(reasoning=data["reasoning"])

        else:
            raise DBError("Invalid decision_info JSON structure")

    # --------------------------------------------------------------------
    # TABLE CREATION
    # --------------------------------------------------------------------

    def create_table(self, cursor: Any):
        try:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS decision_record (
                    id SERIAL PRIMARY KEY,
                    source VARCHAR(20) NOT NULL,
                    decision_info JSONB NOT NULL
                );
                """
            )
        except Exception as e:
            raise DBError(f"Failed to create decision_record table: {e}")

    # --------------------------------------------------------------------
    # CREATE
    # --------------------------------------------------------------------

    def create_decision(self, decision_record: DecisionRecord, cursor: Any) -> int:
        try:
            serialized_info = json.dumps(
                self._serialize_decision_info(decision_record.decision_info)
            )

            cursor.execute(
                """
                INSERT INTO decision_record (source, decision_info)
                VALUES (%s, %s)
                RETURNING id;
                """,
                (decision_record.source.value, serialized_info),
            )
            # logger.debug(cursor.fetchone())

            decision_id = cursor.fetchone()["id"]
            return decision_id

        except Exception as e:
            raise DBError(f"Failed to create decision record: {e}")

    # --------------------------------------------------------------------
    # READ
    # --------------------------------------------------------------------

    def get_decision_by_id(self, id: int, cursor: Any) -> DecisionRecord:
        try:
            cursor.execute(
                """
                SELECT id, source, decision_info
                FROM decision_record
                WHERE id = %s;
                """,
                (id,),
            )

            row = cursor.fetchone()
            logger.info(row)
            if not row:
                raise DBError(f"DecisionRecord not found: {id}")

            decision_info = self._deserialize_decision_info(row["decision_info"])

            return DecisionRecord(
                id=row["id"],
                source=DecisionSource(row["source"]),
                decision_info=decision_info,
            )
        except Exception as e:
            raise DBError(f"Failed to get decision record: {e}")

    # --------------------------------------------------------------------
    # READ + FOR UPDATE (row lock)
    # --------------------------------------------------------------------

    def get_decision_by_id_for_update(self, id: int, cursor: Any) -> DecisionRecord:
        try:
            cursor.execute(
                """
                SELECT id, source, decision_info
                FROM decision_record
                WHERE id = %s
                FOR UPDATE;
                """,
                (id,),
            )

            row = cursor.fetchone()
            if not row:
                raise DBError(f"DecisionRecord not found: {id}")

            decision_info = self._deserialize_decision_info(row["decision_info"])

            return DecisionRecord(
                id=row["id"],
                source=DecisionSource(row["source"]),
                decision_info=decision_info,
            )
        except Exception as e:
            raise DBError(f"Failed to lock decision record: {e}")
