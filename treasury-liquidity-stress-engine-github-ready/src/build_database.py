from database import DB_PATH, SQL_DIR, OUTPUTS_DIR, execute_sql_script, fetch_all


def create_project_directories() -> None:
    """
    Create required project directories if they do not already exist.
    """
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    (OUTPUTS_DIR / "charts").mkdir(parents=True, exist_ok=True)
    (OUTPUTS_DIR / "tables").mkdir(parents=True, exist_ok=True)


def reset_database() -> None:
    """
    Delete the existing SQLite database so the project can be rebuilt cleanly.
    """
    if DB_PATH.exists():
        DB_PATH.unlink()


def build_schema() -> None:
    """
    Build the SQLite database schema from schema.sql.
    """
    schema_path = SQL_DIR / "schema.sql"
    execute_sql_script(schema_path)


def seed_database() -> None:
    """
    Load synthetic treasury data into the SQLite database from seed_data.sql.
    """
    seed_path = SQL_DIR / "seed_data.sql"
    execute_sql_script(seed_path)


def build_views() -> None:
    """
    Build reusable SQL analytics views from views.sql.
    """
    views_path = SQL_DIR / "views.sql"
    execute_sql_script(views_path)


def list_database_tables() -> list[str]:
    """
    Return a list of user-created tables in the SQLite database.
    """
    rows = fetch_all(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        ORDER BY name;
        """
    )

    return [row["name"] for row in rows]


def list_database_views() -> list[str]:
    """
    Return a list of user-created views in the SQLite database.
    """
    rows = fetch_all(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'view'
        ORDER BY name;
        """
    )

    return [row["name"] for row in rows]


def get_table_counts() -> dict[str, int]:
    """
    Return row counts for each user-created database table.
    """
    counts: dict[str, int] = {}

    for table_name in list_database_tables():
        rows = fetch_all(f"SELECT COUNT(*) AS row_count FROM {table_name};")
        counts[table_name] = int(rows[0]["row_count"])

    return counts


def main() -> None:
    """
    Rebuild the database, load seed data, build views, and print validation counts.
    """
    create_project_directories()
    reset_database()
    build_schema()
    seed_database()
    build_views()

    print("Database created, seeded, and prepared with SQL views successfully.")
    print(f"Database path: {DB_PATH}")
    print()
    print("Table row counts:")

    for table_name, row_count in get_table_counts().items():
        print(f"- {table_name}: {row_count} rows")

    print()
    print("Created views:")

    for view_name in list_database_views():
        print(f"- {view_name}")


if __name__ == "__main__":
    main()
