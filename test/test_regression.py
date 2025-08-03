"""Simple regression tests for the Toubib connector."""
import os
import sys
import duckdb

# set to the path src to impoprt functions
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from settings import test_path
from sql_queries import CREATE_CHANGE_LOG_TABLE, CREATE_PATIENTS_TABLE

test_path = test_path()
os.environ["DESTINATION_DUCKDB_PATH"] = test_path
TEST_DB_PATH = "/data/test.duckdb"


def setup_test_db():
    """Create test database with tables."""
    with duckdb.connect(test_path) as conn:
        conn.sql(CREATE_PATIENTS_TABLE)
        conn.sql(CREATE_CHANGE_LOG_TABLE)
    print("database created")


def cleanup():
    """Clean up test database."""
    if os.path.exists(test_path):
        os.remove(test_path)
    print("cleaned up the test database")


def run_all_tests():
    """Run all regression tests."""
    print("\n=== Running Regression Tests ===\n")

    try:
        setup_test_db()
        # @TODO duplicate check

        print("\n Unit test passed\n")

    except AssertionError as e:
        print(f"\nTest failed: {e}\n")
        raise
    finally:
        cleanup()


if __name__ == "__main__":
    run_all_tests()
