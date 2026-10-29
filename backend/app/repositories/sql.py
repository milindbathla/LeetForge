"""SQL-backed persistent job repository supporting PostgreSQL and SQLite."""

from contextlib import contextmanager
import json
import logging
from pathlib import Path
import sqlite3
import threading
from typing import Any

from app.api.schemas import StageEvent
from app.models.job import JobRecord, _utc_now_iso
from app.repositories.base import JobRepository

logger = logging.getLogger(__name__)

# Import psycopg2 dynamically so lack of Postgres environment doesn't break SQLite
try:
    import psycopg2
    import psycopg2.pool
    from psycopg2.extras import RealDictCursor
    HAS_PSYCOPG2 = True
except ImportError:
    HAS_PSYCOPG2 = False


class SQLJobRepository(JobRepository):
    """Production-grade SQL repository supporting PostgreSQL and SQLite with automatic schema setup."""

    def __init__(
        self,
        database_url: str,
        max_events: int = 100,
        pool_min: int = 1,
        pool_max: int = 10,
    ) -> None:
        self.raw_url = database_url.strip()
        self.max_events = max_events

        # Determine dialect
        if self.raw_url.startswith("postgres://") or self.raw_url.startswith("postgresql://"):
            if not HAS_PSYCOPG2:
                raise RuntimeError(
                    "psycopg2-binary is required for PostgreSQL persistence. "
                    "Install with: pip install psycopg2-binary"
                )
            self._is_postgres = True
            self._is_sqlite = False
            # Render and Heroku use 'postgres://', normalize to 'postgresql://' for standard driver support
            self._database_url = (
                self.raw_url.replace("postgres://", "postgresql://", 1)
                if self.raw_url.startswith("postgres://")
                else self.raw_url
            )
            self._pool = psycopg2.pool.ThreadedConnectionPool(
                minconn=pool_min,
                maxconn=pool_max,
                dsn=self._database_url,
            )
            self._param = "%s"
            self._sqlite_conn = None
            self._sqlite_lock = None
        elif self.raw_url.startswith("sqlite://"):
            self._is_postgres = False
            self._is_sqlite = True
            sqlite_target = self.raw_url.replace("sqlite:///", "").replace("sqlite://", "")
            if sqlite_target in (":memory:", "", "memory"):
                self._sqlite_path = ":memory:"
            else:
                db_file = Path(sqlite_target)
                db_file.parent.mkdir(parents=True, exist_ok=True)
                self._sqlite_path = str(db_file)

            self._sqlite_lock = threading.Lock()
            self._sqlite_conn = sqlite3.connect(
                self._sqlite_path,
                check_same_thread=False,
                autocommit=False,
            )
            self._sqlite_conn.row_factory = sqlite3.Row
            self._pool = None
            self._param = "?"
        else:
            raise ValueError(
                f"Unsupported database URL scheme in: {self.raw_url[:15]}... "
                "Supported schemes are 'postgresql://', 'postgres://', or 'sqlite://'."
            )

        # Initialize schema tables and indexes
        self._init_schema()

    @contextmanager
    def _get_connection(self):
        """Context manager yielding a transactional connection."""
        if self._is_postgres:
            conn = self._pool.getconn()
            try:
                yield conn
                conn.commit()
            except Exception:
                if conn and not conn.closed:
                    conn.rollback()
                raise
            finally:
                if conn:
                    self._pool.putconn(conn)
        else:
            with self._sqlite_lock:
                try:
                    yield self._sqlite_conn
                    self._sqlite_conn.commit()
                except Exception:
                    self._sqlite_conn.rollback()
                    raise

    def _init_schema(self) -> None:
        """Create tables and indexes if they do not exist."""
        p = self._param
        event_id_type = "SERIAL PRIMARY KEY" if self._is_postgres else "INTEGER PRIMARY KEY AUTOINCREMENT"

        create_jobs_sql = """
        CREATE TABLE IF NOT EXISTS leetforge_jobs (
            job_id VARCHAR(64) PRIMARY KEY,
            problem_id INTEGER NOT NULL,
            status VARCHAR(32) NOT NULL,
            current_stage VARCHAR(64) NOT NULL,
            max_repairs INTEGER NOT NULL DEFAULT 3,
            max_events INTEGER NOT NULL DEFAULT 100,
            created_at VARCHAR(64) NOT NULL,
            updated_at VARCHAR(64) NOT NULL,
            problem_data TEXT,
            solutions_data TEXT,
            test_generation_data TEXT,
            evaluation_data TEXT,
            repair_attempts INTEGER NOT NULL DEFAULT 0,
            repair_status VARCHAR(32) NOT NULL DEFAULT 'not_needed',
            repair_history TEXT,
            warnings TEXT,
            error TEXT,
            error_category VARCHAR(64),
            failed_stage VARCHAR(64)
        );
        """

        create_events_sql = f"""
        CREATE TABLE IF NOT EXISTS leetforge_events (
            id {event_id_type},
            job_id VARCHAR(64) NOT NULL,
            stage VARCHAR(64) NOT NULL,
            event VARCHAR(64) NOT NULL,
            message TEXT NOT NULL,
            timestamp VARCHAR(64) NOT NULL,
            data TEXT
        );
        """

        idx_events = "CREATE INDEX IF NOT EXISTS idx_leetforge_events_job_id ON leetforge_events(job_id);"
        idx_jobs = "CREATE INDEX IF NOT EXISTS idx_leetforge_jobs_created_at ON leetforge_jobs(created_at);"

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(create_jobs_sql)
            cursor.execute(create_events_sql)
            cursor.execute(idx_events)
            cursor.execute(idx_jobs)

        logger.info(
            "SQLJobRepository initialized schema successfully (dialect: %s).",
            "PostgreSQL" if self._is_postgres else "SQLite",
        )

    def create_job(self, record: JobRecord) -> None:
        """Persist a new job record."""
        self.update_job(record)

    def update_job(self, record: JobRecord) -> None:
        """Upsert a job record."""
        p = self._param
        d = record.to_dict()

        sql = f"""
        INSERT INTO leetforge_jobs (
            job_id, problem_id, status, current_stage, max_repairs, max_events,
            created_at, updated_at, problem_data, solutions_data, test_generation_data,
            evaluation_data, repair_attempts, repair_status, repair_history, warnings,
            error, error_category, failed_stage
        ) VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p}, {p}, {p}, {p}, {p}, {p}, {p}, {p}, {p}, {p}, {p}, {p}, {p})
        ON CONFLICT (job_id) DO UPDATE SET
            status = EXCLUDED.status,
            current_stage = EXCLUDED.current_stage,
            updated_at = EXCLUDED.updated_at,
            problem_data = EXCLUDED.problem_data,
            solutions_data = EXCLUDED.solutions_data,
            test_generation_data = EXCLUDED.test_generation_data,
            evaluation_data = EXCLUDED.evaluation_data,
            repair_attempts = EXCLUDED.repair_attempts,
            repair_status = EXCLUDED.repair_status,
            repair_history = EXCLUDED.repair_history,
            warnings = EXCLUDED.warnings,
            error = EXCLUDED.error,
            error_category = EXCLUDED.error_category,
            failed_stage = EXCLUDED.failed_stage;
        """

        params = (
            d["job_id"],
            d["problem_id"],
            d["status"],
            d["current_stage"],
            d["max_repairs"],
            d["max_events"],
            d["created_at"],
            d["updated_at"],
            json.dumps(d["problem"]) if d["problem"] else None,
            json.dumps(d["solutions"]) if d["solutions"] else None,
            json.dumps(d["test_generation"]) if d["test_generation"] else None,
            json.dumps(d["evaluation"]) if d["evaluation"] else None,
            d["repair_attempts"],
            d["repair_status"],
            json.dumps(d["repair_history"]),
            json.dumps(d["warnings"]),
            d["error"],
            d["error_category"],
            d["failed_stage"],
        )

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, params)

    def get_job(self, job_id: str) -> JobRecord | None:
        """Retrieve job record from database, reconstructing full state and events."""
        p = self._param
        sql = f"SELECT * FROM leetforge_jobs WHERE job_id = {p};"

        with self._get_connection() as conn:
            if self._is_postgres:
                cursor = conn.cursor(cursor_factory=RealDictCursor)
            else:
                cursor = conn.cursor()

            cursor.execute(sql, (job_id,))
            row = cursor.fetchone()
            if not row:
                return None

            row_dict = dict(row)

        # Deserialize JSON payloads
        row_dict["problem"] = json.loads(row_dict["problem_data"]) if row_dict.get("problem_data") else None
        row_dict["solutions"] = json.loads(row_dict["solutions_data"]) if row_dict.get("solutions_data") else None
        row_dict["test_generation"] = (
            json.loads(row_dict["test_generation_data"]) if row_dict.get("test_generation_data") else None
        )
        row_dict["evaluation"] = json.loads(row_dict["evaluation_data"]) if row_dict.get("evaluation_data") else None
        row_dict["repair_history"] = json.loads(row_dict["repair_history"]) if row_dict.get("repair_history") else []
        row_dict["warnings"] = json.loads(row_dict["warnings"]) if row_dict.get("warnings") else []

        # Load events
        events = self.get_events(job_id)
        return JobRecord.from_dict(row_dict, events=events)

    def list_jobs(self, limit: int = 50) -> list[JobRecord]:
        """List recent jobs ordered by creation timestamp descending."""
        p = self._param
        sql = f"SELECT * FROM leetforge_jobs ORDER BY created_at DESC LIMIT {p};"

        with self._get_connection() as conn:
            if self._is_postgres:
                cursor = conn.cursor(cursor_factory=RealDictCursor)
            else:
                cursor = conn.cursor()

            cursor.execute(sql, (limit,))
            rows = cursor.fetchall()

        records: list[JobRecord] = []
        for r in rows:
            row_dict = dict(r)
            row_dict["problem"] = json.loads(row_dict["problem_data"]) if row_dict.get("problem_data") else None
            row_dict["solutions"] = json.loads(row_dict["solutions_data"]) if row_dict.get("solutions_data") else None
            row_dict["test_generation"] = (
                json.loads(row_dict["test_generation_data"]) if row_dict.get("test_generation_data") else None
            )
            row_dict["evaluation"] = json.loads(row_dict["evaluation_data"]) if row_dict.get("evaluation_data") else None
            row_dict["repair_history"] = json.loads(row_dict["repair_history"]) if row_dict.get("repair_history") else []
            row_dict["warnings"] = json.loads(row_dict["warnings"]) if row_dict.get("warnings") else []
            records.append(JobRecord.from_dict(row_dict))

        return records

    def append_event(self, job_id: str, event: StageEvent) -> None:
        """Persist a single execution event for a job."""
        p = self._param
        sql = f"""
        INSERT INTO leetforge_events (job_id, stage, event, message, timestamp, data)
        VALUES ({p}, {p}, {p}, {p}, {p}, {p});
        """
        params = (
            job_id,
            event.stage,
            event.event,
            event.message,
            event.timestamp,
            json.dumps(event.data) if event.data else None,
        )

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, params)

    def get_events(self, job_id: str, offset: int = 0) -> list[StageEvent]:
        """Retrieve stored events for a job from offset."""
        p = self._param
        sql = f"SELECT stage, event, message, timestamp, data FROM leetforge_events WHERE job_id = {p} ORDER BY id ASC;"

        with self._get_connection() as conn:
            if self._is_postgres:
                cursor = conn.cursor(cursor_factory=RealDictCursor)
            else:
                cursor = conn.cursor()

            cursor.execute(sql, (job_id,))
            rows = cursor.fetchall()

        events: list[StageEvent] = []
        for r in rows:
            row_dict = dict(r)
            data_val = json.loads(row_dict["data"]) if row_dict.get("data") else None
            events.append(
                StageEvent(
                    job_id=job_id,
                    stage=row_dict["stage"],
                    event=row_dict["event"],
                    message=row_dict["message"],
                    timestamp=row_dict["timestamp"],
                    data=data_val,
                )
            )

        return events[offset:]

    def count_active_jobs(self) -> int:
        """Return the count of currently active (pending or running) jobs."""
        sql = "SELECT COUNT(*) FROM leetforge_jobs WHERE status IN ('pending', 'running');"
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql)
            row = cursor.fetchone()
            return int(row[0]) if row else 0

    def recover_interrupted_jobs(self) -> int:
        """Safely transition any unfinished jobs across server restarts without repeating LLM calls."""
        p = self._param
        select_sql = "SELECT job_id, current_stage FROM leetforge_jobs WHERE status IN ('pending', 'running');"

        with self._get_connection() as conn:
            if self._is_postgres:
                cursor = conn.cursor(cursor_factory=RealDictCursor)
            else:
                cursor = conn.cursor()

            cursor.execute(select_sql)
            interrupted = cursor.fetchall()

        if not interrupted:
            return 0

        now = _utc_now_iso()
        count = 0
        update_sql = f"""
        UPDATE leetforge_jobs
        SET status = 'failed',
            error = {p},
            error_category = 'SERVER_RESTARTED_INTERRUPTED',
            failed_stage = {p},
            updated_at = {p}
        WHERE job_id = {p};
        """

        insert_ev_sql = f"""
        INSERT INTO leetforge_events (job_id, stage, event, message, timestamp, data)
        VALUES ({p}, {p}, 'job_failed', {p}, {p}, {p});
        """

        error_message = (
            "Job execution was interrupted due to server shutdown or restart. "
            "Please submit a new solve job if you would like to retry."
        )

        with self._get_connection() as conn:
            cursor = conn.cursor()
            for r in interrupted:
                row_dict = dict(r)
                jid = row_dict["job_id"]
                stage = row_dict.get("current_stage") or "unknown"

                cursor.execute(update_sql, (error_message, stage, now, jid))
                event_data = json.dumps(
                    {
                        "error": error_message,
                        "error_category": "SERVER_RESTARTED_INTERRUPTED",
                        "failed_stage": stage,
                    }
                )
                cursor.execute(
                    insert_ev_sql,
                    (
                        jid,
                        stage,
                        "Job execution interrupted by server restart.",
                        now,
                        event_data,
                    ),
                )
                count += 1

        logger.warning(
            "Recovered %d interrupted jobs after server restart. Transitioned to failed status.",
            count,
        )
        return count

    def close(self) -> None:
        """Release SQLite connection or PostgreSQL connection pool."""
        if self._is_sqlite and self._sqlite_conn:
            with self._sqlite_lock:
                try:
                    self._sqlite_conn.close()
                except Exception:
                    pass
                self._sqlite_conn = None
        elif self._is_postgres and self._pool:
            try:
                self._pool.closeall()
            except Exception:
                pass
