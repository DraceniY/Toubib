"""Initiate database by creating schemas for patients."""
import duckdb

from settings import database_path
from sql_queries import CREATE_CHANGE_LOG_TABLE, CREATE_PATIENTS_TABLE


def initiate_database():
    """
    Connect to database and initiate it by creating empty table and changelog for patients.
    """
    with duckdb.connect(database_path()) as conn:
        # patients table
        conn.sql(CREATE_PATIENTS_TABLE)

        # change log table
        conn.sql(CREATE_CHANGE_LOG_TABLE)

        print("Toubib Database initialized with those two tables:")
        conn.sql("SHOW ALL TABLES").show()


def main():
    """
    Main function for init_db module.
    """
    initiate_database()


if __name__ == "__main__":
    main()
