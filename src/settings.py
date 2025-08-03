"""Settings that parse config file."""
import configparser
import os
import sys
from functools import lru_cache


@lru_cache(maxsize=None)
def _get_config():
    """
    Parse config and get the fields.
    Returns:
        config object containing fields to parse.
    """
    src_directory = os.path.dirname(os.path.abspath(sys.argv[0]))
    config = configparser.ConfigParser()
    config.read(f"{src_directory}/config.ini")

    return config


@lru_cache(maxsize=None)
def base_url_toubib() -> str:
    """
    Get URL Toubib API.
    Return:
        url: url API toubib.
    """
    return _get_config()["Toubib"]["API_BASEURL"]


def test_path() -> str:
    """
    Get test path
    Return:
        path of test database
    """
    return str(_get_config()["Toubib"]["TEST_DB_PATH"])


def database_path() -> str:
    """
    Get database path
    Return:
        path of database
    """
    return str(_get_config()["Toubib"]["DATABASE_PATH"])


@lru_cache(maxsize=None)
def patients_list_url_toubib() -> str:
    """
    Get URL Toubib API.
    Return:
        url: url API toubib.
    """
    return _get_config()["Toubib"]["API_PATIENTSURL"]
