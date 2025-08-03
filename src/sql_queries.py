"""SQL queries for the Toubib API connector."""

# Create  two tables for init-db
CREATE_PATIENTS_TABLE = """
CREATE TABLE IF NOT EXISTS patients (
    id INTEGER PRIMARY KEY,
    email VARCHAR NOT NULL,
    first_name VARCHAR NOT NULL,
    last_name VARCHAR NOT NULL,
    date_of_birth DATE NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    total_visits INTEGER NOT NULL
)
"""

CREATE_CHANGE_LOG_TABLE = """
CREATE TABLE IF NOT EXISTS patient_change_log (
    id BIGINT NOT NULL,
    patient_id INTEGER NOT NULL,
    event_type VARCHAR NOT NULL,
    event_timestamp TIMESTAMP NOT NULL,
    old_data JSON,
    new_data JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
"""

# Insert/Update patient
UPSERT_PATIENT = """
INSERT INTO patients (id, email, first_name, last_name, date_of_birth, created_at, updated_at, total_visits)
SELECT 
    id,
    email,
    first_name,
    last_name,
    CAST(date_of_birth AS DATE),
    CAST(created_at AS TIMESTAMP),
    CAST(updated_at AS TIMESTAMP),
    total_visits
FROM temp_patients
ON CONFLICT (id) DO UPDATE SET
    email = EXCLUDED.email,
    first_name = EXCLUDED.first_name,
    last_name = EXCLUDED.last_name,
    date_of_birth = EXCLUDED.date_of_birth,
    updated_at = EXCLUDED.updated_at,
    total_visits = EXCLUDED.total_visits
"""

# Insert change log
INSERT_CHANGE_LOG = """
INSERT INTO patient_change_log (
    id, patient_id, event_type, event_timestamp, old_data, new_data, created_at
)
VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
"""

# Useful queties for debbuging
SELECT_PATIENT_BY_ID = "SELECT * FROM patients WHERE id = ?"
SELECT_ALL_PATIENTS = "SELECT * FROM patients ORDER BY id DESC"
SELECT_CHANGE_LOG = (
    "SELECT * FROM patient_change_log ORDER BY event_timestamp DESC LIMIT 10"
)
