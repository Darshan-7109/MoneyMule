
"""SQLite persistence for MoneyMule investigations."""

import json
import os
import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def _database_path() -> Path:
    """Return the configured SQLite database path."""

    configured_path = os.getenv(
        "MONEYMULE_DB_PATH",
        "data/moneymule.sqlite3",
    )

    return Path(configured_path)


def _connect() -> sqlite3.Connection:
    """Connect to SQLite and ensure the investigations table exists."""

    database_path = _database_path()
    database_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(database_path)

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS investigations (
            investigation_id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            result_json TEXT NOT NULL
        )
        """
    )

    connection.commit()

    return connection


def save_investigation(result: dict[str, Any]) -> dict[str, Any]:
    """Persist an investigation result and return its metadata."""

    investigation_id = str(uuid.uuid4())
    created_at = datetime.now(UTC).isoformat()

    serialized_result = json.dumps(result)

    with _connect() as connection:
        connection.execute(
            """
            INSERT INTO investigations (
                investigation_id,
                created_at,
                result_json
            )
            VALUES (?, ?, ?)
            """,
            (
                investigation_id,
                created_at,
                serialized_result,
            ),
        )

    return {
        "investigation_id": investigation_id,
        "created_at": created_at,
        "result": result,
    }


def get_investigation(
    investigation_id: str,
) -> dict[str, Any] | None:
    """Retrieve a persisted investigation by ID."""

    with _connect() as connection:
        row = connection.execute(
            """
            SELECT investigation_id, created_at, result_json
            FROM investigations
            WHERE investigation_id = ?
            """,
            (investigation_id,),
        ).fetchone()

    if row is None:
        return None

    return {
        "investigation_id": row[0],
        "created_at": row[1],
        "result": json.loads(row[2]),
    }

def list_investigations(limit: int = 20) -> list[dict[str, Any]]:
    """List recent investigations with summary metadata."""

    with _connect() as connection:
        rows = connection.execute(
            """
            SELECT investigation_id, created_at, result_json
            FROM investigations
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    investigations = []

    for investigation_id, created_at, result_json in rows:
        result = json.loads(result_json)

        investigations.append(
            {
                "investigation_id": investigation_id,
                "created_at": created_at,
                "summary": result.get("summary", {}),
            }
        )

    return investigations
