from pathlib import Path
import sqlite3
from typing import Any, Iterable


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
SQL_DIR = PROJECT_ROOT / "sql"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
DB_PATH = DATA_DIR / "treasury.db"


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """
    Create and return a SQLite database connection.

    The connection uses:
    - foreign key enforcement
    - row_factory so query results can be accessed by column name
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(db_path)
    connection.execute("PRAGMA foreign_keys = ON;")
    connection.row_factory = sqlite3.Row

    return connection


def execute_sql_script(script_path: Path, db_path: Path = DB_PATH) -> None:
    """
    Execute a full SQL script against the SQLite database.

    Parameters:
        script_path: Path to the SQL script.
        db_path: Path to the SQLite database file.
    """
    if not script_path.exists():
        raise FileNotFoundError(f"SQL script not found: {script_path}")

    sql_script = script_path.read_text(encoding="utf-8")

    with get_connection(db_path) as connection:
        connection.executescript(sql_script)
        connection.commit()


def fetch_all(
    query: str,
    params: Iterable[Any] | None = None,
    db_path: Path = DB_PATH,
) -> list[sqlite3.Row]:
    """
    Run a SELECT query and return all rows.

    Parameters:
        query: SQL SELECT query.
        params: Optional query parameters.
        db_path: Path to the SQLite database file.
    """
    if params is None:
        params = []

    with get_connection(db_path) as connection:
        cursor = connection.execute(query, params)
        return cursor.fetchall()


def execute_query(
    query: str,
    params: Iterable[Any] | None = None,
    db_path: Path = DB_PATH,
) -> None:
    """
    Execute a single SQL query that modifies the database.

    Parameters:
        query: SQL query.
        params: Optional query parameters.
        db_path: Path to the SQLite database file.
    """
    if params is None:
        params = []

    with get_connection(db_path) as connection:
        connection.execute(query, params)
        connection.commit()
