"""Connector module that fetch data and feed it to database with webhook support."""
import json
import logging
import sys
import urllib.request
from datetime import datetime
from typing import Dict, Optional

import duckdb
import pandas as pd

import settings
from sql_queries import (INSERT_CHANGE_LOG, SELECT_ALL_PATIENTS,
                         SELECT_CHANGE_LOG, SELECT_PATIENT_BY_ID,
                         UPSERT_PATIENT)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_PATH = settings.database_path()


def get_request(url: str) -> json:
    """
    Get first request from Toubib API.
    Returns
    data: Return jsonl data if the response is passed otherwise an exception.
    """
    method = "GET"

    try:
        request = urllib.request.Request(url, method=method)
        with urllib.request.urlopen(request) as response:
            if response.status == 200:
                data = response.read().decode()
                return json.loads(data)
            else:
                raise Exception(f"Failed connection {response.status}")
    except Exception as e:
        logger.error(f"Error in the function get_request {str(e)}")
        raise e


def get_metadata(data):
    """
    Get metadata information to retrieve all data pagination.
    Return:
        total_items: Total number of items in the collection
    """
    meta = data.get("meta", {})
    total_items = meta.get("total_items", 0)
    return total_items


def get_all_data(url: str) -> pd.DataFrame:
    """
    Fetches all data from an API that supports pagination.
    Calls the `get_request` function for each page.

    Args:
        url (str): The base URL of the API (without the page parameter).

    Returns:
        pd.DataFrame: A DataFrame containing all the fetched data across all pages.
    """
    patients_list = []
    # Get first page to get total items
    data_df = get_request(url)
    total_items = get_metadata(data_df)
    limit = 100
    full_pages_offset = total_items - (total_items % limit)

    logger.info(f"Starting fetch of {total_items} patients....")

    # Fetch all full pages
    for offset in range(0, full_pages_offset, limit):
        page_url = f"{url}?sort_field=id&sort_dir=asc&offset={offset}&limit={limit}"
        data_df = get_request(page_url)
        data_json = data_df.get("data", [])
        patients_list.extend(data_json)

    # Fetch last parial if exists
    if total_items % limit != 0:
        last_offset = full_pages_offset
        page_url = (
            f"{url}?sort_field=id&sort_dir=asc&offset={last_offset}&limit={limit}"
        )
        data_df = get_request(page_url)
        data_json = data_df.get("data", [])
        patients_list.extend(data_json)

    full_data_df = pd.DataFrame(patients_list).sort_values(by=["id"])

    return full_data_df


# main orchest
def feed_database(data: pd.DataFrame):
    """
    Connects to duckdb to insert or update data from API.
    Inputs:
        data: data fetched from API
    """
    with duckdb.connect(DB_PATH) as conn:
        existing_patients = {}
        try:
            # write all fields to not mix with rows and transfert it to dictionary
            result = conn.execute(
                "SELECT id, email, first_name, last_name, date_of_birth, created_at, updated_at, total_visits FROM patients"
            ).fetchall()
            for row in result:
                existing_patients[row[0]] = {
                    "id": row[0],
                    "email": row[1],
                    "first_name": row[2],
                    "last_name": row[3],
                    "date_of_birth": str(row[4]) if row[4] else None,
                    "created_at": str(row[5]) if row[5] else None,
                    "updated_at": str(row[6]) if row[6] else None,
                    "total_visits": row[7],
                }
        except Exception as e:
            logger.warning(f"Problem on extracting the data: {str(e)}")
        # we create temporary data
        conn.register("temp_patients", data)
        # Add patients data
        conn.sql(UPSERT_PATIENT)
        new_patients = []
        updated_patients = []

        # Log changes only for new and actually updated patients
        for _, patient in data.iterrows():
            patient_dict = patient.to_dict()
            patient_id = patient_dict["id"]

            if patient_id in existing_patients:
                # Check if actually updated
                old_data = existing_patients[patient_id]
                # by default let's say theres no change
                actual_changes = False
                if (
                    old_data["email"] != patient_dict["email"]
                    or old_data["first_name"] != patient_dict["first_name"]
                    or old_data["last_name"] != patient_dict["last_name"]
                    or old_data["total_visits"] != patient_dict["total_visits"]
                ):
                    actual_changes = True
                # Also check if updated_at changed !!!
                try:
                    old_updated = datetime.fromisoformat(
                        str(old_data["updated_at"]).replace(" ", "T")
                    )
                    new_updated = datetime.fromisoformat(
                        str(patient_dict["updated_at"]).replace(" ", "T")
                    )
                    time_diff = abs((new_updated - old_updated).total_seconds())
                    if (
                        time_diff > 60
                    ):  # lets put if there is more 1 min second we said that theres change
                        actual_changes = True
                except:
                    pass

                if actual_changes:
                    # We update !
                    updated_patients.append(patient_id)
                    log_patient_change(patient_id, "updated", old_data, patient_dict)
                    # case incrementation de la visite
                    logger.info(
                        f"Patient {patient_id} updated: visits={patient_dict['total_visits']} (was {old_data['total_visits']})"
                    )
                    # TODO case for update patient logging info
            else:
                # Case we god new patient
                new_patients.append(patient_id)
                log_patient_change(patient_id, "created", None, patient_dict)
                logger.info(
                    f"New patient {patient_id} created: {patient_dict['first_name']} {patient_dict['last_name']}"
                )

        if new_patients or updated_patients:
            logger.info(
                f"The synchronization is completed: {len(new_patients)} new patients, {len(updated_patients)} updated patients"
            )
            # just to not print ALL patients when we update let's put on 10
            if len(new_patients) <= 10 and new_patients:
                logger.info(f"New patient IDs {new_patients}")
            elif new_patients:
                logger.info(
                    f"New patient IDs {new_patients[:10]} and there is {len(new_patients) - 10} more"
                )

            if len(updated_patients) <= 10 and updated_patients:
                logger.info(f"Updated patient IDs {updated_patients}")
            elif updated_patients:
                logger.info(
                    f"Updated patient IDs {updated_patients[:10]}  and there is {len(updated_patients) - 10} more"
                )
        else:
            logger.info("The Synchronization is complete, there is no changes detected")


def get_patient_old_data(patient_id: int) -> Optional[Dict]:
    """
    Get existing patient data for audit trail.

    Args:
        patient_id: Patient ID to fetch

    Returns:
        Dictionary with patient data or None if not found
    """
    try:
        with duckdb.connect(DB_PATH) as conn:
            result = conn.execute(SELECT_PATIENT_BY_ID, [patient_id]).fetchone()
            if result:
                columns = [desc[0] for desc in conn.description]
                return dict(zip(columns, result))
    except Exception as e:
        logger.warning(f"Could not fetch old data for patient {patient_id}: {str(e)}")
    return None


def get_next_log_id() -> int:
    """
    Get the next ID incremented becaues duckdb doesn't increment automatically for change log.

    Returns:
        Next available ID
    """
    try:
        with duckdb.connect(DB_PATH) as conn:
            # get maximum number no null and +1 that we can get the latest added ID
            result = conn.execute(
                "SELECT COALESCE(MAX(id), 0) + 1 FROM patient_change_log"
            ).fetchone()
            return result[0] if result else 1
    except Exception as e:
        logger.warning(
            f"Warning there is not attempt to get the maximum ID patient from patient_change_log {str(e)}"
        )
        # lets put 1 because if we have 0 so it said 1 id first (rare case)
        return 1


def log_patient_change(
    patient_id: int,
    event_type: str,
    old_data: Optional[Dict] = None,
    new_data: Dict = None,
):
    """
    Insert information log patient to track it.
    Args:
        patient_id: ID of the patient.
        event_type: type of event created or update.
        old_data: json content of the previous data
        new data: json content of the current data if updated.
    """
    try:
        with duckdb.connect(DB_PATH) as conn:
            next_id = get_next_log_id()

            logger.info(
                f"Logging change event {event_type} for patient {patient_id}, ID: {next_id}"
            )

            conn.execute(
                INSERT_CHANGE_LOG,
                [
                    next_id,
                    patient_id,
                    event_type,
                    datetime.now(),
                    json.dumps(old_data) if old_data else None,
                    json.dumps(new_data) if new_data else None,
                ],
            )

            logger.info(f"Successfully logged patient change!!!")
    except Exception as e:
        logger.error(f"Error logging change for patient {patient_id}: {str(e)}")
        raise


def show_database():
    """
    Show last fields of the database if added.
    """
    with duckdb.connect(DB_PATH) as conn:
        conn.sql(SELECT_ALL_PATIENTS).show()


def show_change_log():
    """
    Show recent changes from log
    """
    with duckdb.connect(DB_PATH) as conn:
        conn.sql(SELECT_CHANGE_LOG).show()


def main():
    """
    Main function 
    """
    patients_list_url = settings.patients_list_url_toubib()
    if len(sys.argv) > 1:
        if sys.argv[1] == "show-db":
            # Show last 10 entreis of the database
            show_database()
        elif sys.argv[1] == "show-log":
            # Show change log
            show_change_log()
        elif sys.argv[1] == "sync":
            # Synchronize patients update
            data = get_all_data(patients_list_url)
            feed_database(data)
        else:
            print(
                "How to use the connector run this: python connector.py [show-db|show-log|sync]"
            )
    else:
        data = get_all_data(patients_list_url)
        feed_database(data)


if __name__ == "__main__":
    main()
