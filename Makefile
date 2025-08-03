help:
	@echo " Welcome to Toubib API, please use those commands to run the pipeline:"
	@echo "  make build -  build image Docker"
	@echo "  make init-db - initialize the DuckDB database"
	@echo "  make run  - run the connector to fetch all patients from API (use it first time)"
	@echo ""
	@echo "Additional commands:"
	@echo "  make show-db   - see last content of database"
	@echo "  make show-log  - show change in the log"
	@echo "  make sync-patients - run to synchronize manually"
	@echo "  make periodic - run to synchronize each 5 min, you should stop"

# Build Docker image
build:
	docker build -t toubib_connector .

# Initialize database (we clean  it first to avoid data corruption)
init-db:
	@mkdir -p data
	@rm -f data/database.db
	docker run --rm --interactive --tty  -e DESTINATION_DUCKDB_PATH=/data/database.db -v ./data:/data toubib_connector python src/init_db.py

# Run the connector
run:
	docker run --rm --interactive --tty --network toubib_network -e API_BASEURL="http://toubib:8000" -e DESTINATION_DUCKDB_PATH=/data/database.db -v ./data:/data toubib_connector

# Show latest content of the database
show-db:
	docker run --rm --interactive --tty -e DESTINATION_DUCKDB_PATH=/data/database.db -v ./data:/data toubib_connector python src/connector.py show-db

# Show the log
show-log:
	docker run --rm --interactive --tty -e DESTINATION_DUCKDB_PATH=/data/database.db -v ./data:/data toubib_connector python src/connector.py show-log

# Synchronize patients this is more manually method
sync-patients:
	docker run --rm --interactive --tty --network toubib_network -e API_BASEURL="http://toubib:8000" -e DESTINATION_DUCKDB_PATH=/data/database.db -v ./data:/data toubib_connector python src/connector.py sync

# Sync manually to see the change with detailed logging 
sync-patients-verbose:
	docker run --rm --interactive --tty --network toubib_network -e API_BASEURL="http://toubib:8000" -e DESTINATION_DUCKDB_PATH=/data/database.db -v ./data:/data toubib_connector python src/connector.py sync 2>&1 | tee sync.log

# run periodic
periodic:
	while true; do \
		echo "[$(date)] Starting patient Synchronization..."; \
		make sync-patients-verbose; \
		echo "[$(date)] Synchronization completed, sleep for 5 minutes..."; \
		sleep 300; \
	done
	
# Show last 20 changes from change log
show-recent-changes:
	docker run --rm --interactive --tty -e DESTINATION_DUCKDB_PATH=/data/database.db -v ./data:/data toubib_connector python -c "import duckdb; conn = duckdb.connect('/data/database.db'); conn.sql('SELECT patient_id, event_type, event_timestamp FROM patient_change_log ORDER BY event_timestamp DESC LIMIT 20').show()"

# Show summary of changes
show-change-summary:
	docker run --rm --interactive --tty -e DESTINATION_DUCKDB_PATH=/data/database.db -v ./data:/data toubib_connector python -c "import duckdb; conn = duckdb.connect('/data/database.db'); print('=== Change Summary ==='); conn.sql('SELECT event_type, COUNT(*) as count FROM patient_change_log GROUP BY event_type').show(); print('\n=== Recent Changes ==='); conn.sql(\"SELECT patient_id, event_type, event_timestamp FROM patient_change_log ORDER BY event_timestamp DESC LIMIT 5\").show()"

# Verify the integrity
verify-db:
	docker run --rm --interactive --tty -e DESTINATION_DUCKDB_PATH=/data/database.db -v ./data:/data toubib_connector python -c "import duckdb; conn = duckdb.connect('/data/database.db'); print('Je debug == Status ==='); conn.sql('SELECT COUNT(*) as total_patients, MAX(id) as max_id, MAX(updated_at) as last_update FROM patients').show()"

# Clean the database manually
clean:
	rm -rf data/*.db