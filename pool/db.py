"""The server's state (#45 section 12). SQLite for one box, Postgres for multi-user pools.

    --db <data>/pool.db                    (the default: SQLite)
    --db postgresql://user:pw@host/db      (needs psycopg)

SQL is written once with `?` placeholders and portable types; the Postgres connection rewrites
the placeholders. Claims are conditional UPDATEs, so several server processes can share Postgres.

Tables:
  pools, pool_members           groups of members and machines; role admin | member | viewer, quotas
  members                       people; is_admin = server admin (may create pools)
  codes                         one-time invite and machine codes, each for one pool
  machines                      agents: pool, owner, labels, profile, use policy, last free report
  chunks, artifacts             64 MiB content-addressed chunks; artifacts are manifests of them
  artifact_owners               who may read an artifact (and whose storage quota it counts against)
  artifact_chunks               which chunks an artifact uses
  chunk_proofs                  chunks a member has uploaded the bytes of (dedupe without a leak)
  chunk_locations               which machine caches which chunk (cache affinity, M5 peer fetch)
  models                        named ModelRefs: pool, name, tag -> artifact plus architecture
  jobs, logs                    container runs and their output
  gang_members                  the ranks of a gang (each rank is a job)
  peer_links                    measured machine-to-machine links (islands)
  refs, queues, tasks,          M3 coordination: versioned refs, task queues and their leases and results
  task_leases, task_results     (pool/coord.py)
  rounds, contributions         M5 rounds (pool/rounds.py); round_partials: the island stages of a tree round
  held_artifacts                artifacts whose chunks stay on the machine that made them (tree rounds)
  executions, execution_quota   named, non-dispatchable executions and retained-name counts (pool/executions.py)
  execution_transitions         who accepted and who closed each retained name (at most one row of each)
  execution_access              bounded aggregate counters of server-admin recovery calls (pool/execution_access.py)
  execution_executors           internal, unqualified executor registrations: machine, binding, identity digest
  execution_tickets             at most one dispatch ticket per execution name, never reassigned (pool/executions.py)

The schema is created and upgraded by numbered migrations when the server starts (pool/migrations.py):
to change it, append a migration.
"""

import json
import secrets
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path

FINAL = {"succeeded", "failed", "cancelled"}


def now() -> float:
    return time.time()


def new_id(prefix: str) -> str:
    return prefix + secrets.token_hex(4)


class DB:
    """One connection per thread; `?` placeholders; rows as dicts."""

    dialect = "sqlite"

    def __init__(self):
        self._local = threading.local()
        self.lock = threading.RLock()  # serialises read-then-write sections within this process

    def _connect(self):
        raise NotImplementedError

    def conn(self):
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = self._connect()
            self._local.conn = conn
        return conn

    def _sql(self, sql: str) -> str:
        return sql

    def one(self, sql: str, *args) -> dict | None:
        rows = self.all(sql, *args)
        return rows[0] if rows else None

    def all(self, sql: str, *args) -> list[dict]:
        cursor = self.conn().execute(self._sql(sql), args)
        if cursor.description is None:
            return []
        names = [column[0] for column in cursor.description]
        return [dict(zip(names, row)) for row in cursor.fetchall()]

    def run(self, sql: str, *args) -> int:
        return self.conn().execute(self._sql(sql), args).rowcount

    def many(self, sql: str, rows: list[tuple]) -> None:
        if rows:
            self.conn().cursor().executemany(self._sql(sql), rows)

    @contextmanager
    def transaction(self, lock_timeout_ms: int | None = None):
        """One transaction. `lock_timeout_ms` bounds each wait for a database lock inside it (SQLite:
        the busy timeout of `begin immediate`; Postgres: `set local lock_timeout`), raising the driver's
        own error when exceeded. It does not bound this process's lock, connecting, statements that are
        not waiting on a lock, or the transaction's total time. None (the default): unchanged behaviour.

        A timed transaction is top-level only: if this thread's connection is already in a transaction
        (an enclosing transaction(), a raw BEGIN, or a failed one not yet rolled back), it raises
        TransactionActive before changing any setting. Its commit is then the real commit, and its
        setting cannot outlive it (a Postgres savepoint release would keep a `set local` until the
        outer transaction ends). Untimed nesting keeps its old behaviour."""
        raise NotImplementedError
        yield  # pragma: no cover

    def _savepoint_ready(self, conn) -> bool:
        raise NotImplementedError

    @contextmanager
    def savepoint(self):
        """A savepoint inside this thread's current transaction: if the body raises, its work alone is
        rolled back (the outer transaction's earlier work stays, and the outer transaction stays usable)
        and the exception is re-raised; otherwise it is released. A release is not a commit: nothing is
        committed until the outer transaction commits.

        It needs a valid active transaction: with no transaction (an idle connection) or in a failed
        Postgres transaction it raises NoTransaction before doing anything. Its name is generated here
        (a fixed prefix and 64 random bits, never caller input), which avoids colliding with a caller's
        own savepoint or an enclosing one (a caller would have to pick the same random name)."""
        with self.lock:
            conn = self.conn()
            if not self._savepoint_ready(conn):
                raise NoTransaction("a savepoint needs an active, valid transaction on this connection")
            name = "pool_sp_" + secrets.token_hex(8)
            conn.execute(f"savepoint {name}")
            try:
                yield
            except BaseException:
                conn.execute(f"rollback to savepoint {name}")
                conn.execute(f"release savepoint {name}")
                raise
            conn.execute(f"release savepoint {name}")

    def setup(self) -> None:
        from pool import migrations

        migrations.migrate(self)


class SqliteDB(DB):
    dialect = "sqlite"

    def __init__(self, path: str | Path):
        super().__init__()
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
            with sqlite3.connect(self.path) as probe:  # an M1 database has jobs but no meta table
                tables = {row[0] for row in probe.execute("select name from sqlite_master where type='table'")}
            if "jobs" in tables and "meta" not in tables:
                raise SystemExit(f"{self.path} is an M1 database; M2 does not migrate it: use a new --data folder")
        self.setup()

    def _connect(self):
        conn = sqlite3.connect(self.path, timeout=30, isolation_level=None, check_same_thread=False)
        # Switching a new database to WAL needs an exclusive lock, and this pragma returns "database is
        # locked" at once instead of waiting out the busy timeout: retry while another server holds it.
        deadline = time.monotonic() + 30
        while True:
            try:
                conn.execute("pragma journal_mode=wal")
                break
            except sqlite3.OperationalError as exc:
                if "locked" not in str(exc) or time.monotonic() > deadline:
                    raise
                time.sleep(0.02)
        conn.execute("pragma synchronous=normal")
        return conn

    @contextmanager
    def transaction(self, lock_timeout_ms: int | None = None):
        with self.lock:
            conn = self.conn()
            previous = None
            if lock_timeout_ms is not None:
                ms = lock_timeout_bound(lock_timeout_ms)
                if conn.in_transaction:  # the connection's own state: raw BEGINs count too
                    raise TransactionActive("a timed transaction cannot run inside another transaction")
                previous = conn.execute("pragma busy_timeout").fetchone()[0]
                conn.execute(f"pragma busy_timeout = {ms}")
            try:
                conn.execute("begin immediate")
                try:
                    yield
                    conn.execute("commit")
                except BaseException:
                    conn.execute("rollback")
                    raise
            finally:
                if previous is not None:  # restored even when begin, the body or commit failed
                    conn.execute(f"pragma busy_timeout = {int(previous)}")

    def _savepoint_ready(self, conn) -> bool:
        return conn.in_transaction  # SQLite has no aborted-transaction state: a failed statement leaves it usable


class PostgresDB(DB):
    dialect = "postgres"

    def __init__(self, url: str):
        super().__init__()
        try:
            import psycopg  # noqa: F401
        except ImportError:
            raise SystemExit("a postgresql:// database needs psycopg: pip install 'psycopg[binary]'") from None
        self.url = url
        self.setup()

    def _connect(self):
        import psycopg

        return psycopg.connect(self.url, autocommit=True)

    def _sql(self, sql: str) -> str:
        return sql.replace("%", "%%").replace("?", "%s")

    @contextmanager
    def transaction(self, lock_timeout_ms: int | None = None):
        ms = None if lock_timeout_ms is None else lock_timeout_bound(lock_timeout_ms)
        with self.lock:
            conn = self.conn()
            if ms is not None:
                from psycopg import pq

                if conn.info.transaction_status != pq.TransactionStatus.IDLE:  # raw BEGINs and failed ones too
                    raise TransactionActive("a timed transaction cannot run inside another transaction")
            with conn.transaction():
                if ms is not None:  # top-level, so `set local` ends with this transaction's commit or rollback
                    conn.execute(f"set local lock_timeout = {ms}")
                yield

    def _savepoint_ready(self, conn) -> bool:
        from psycopg import pq

        return conn.info.transaction_status == pq.TransactionStatus.INTRANS  # not IDLE, not INERROR


MAX_LOCK_TIMEOUT_MS = 600_000


class TransactionActive(RuntimeError):
    """A top-level-only transaction was asked for while the connection is already in one."""


class NoTransaction(RuntimeError):
    """A savepoint was asked for outside a valid active transaction."""


def lock_timeout_bound(ms) -> int:
    """A lock wait in whole milliseconds, 1 to 10 minutes (never 0: both databases read 0 as "forever"
    or "never wait" differently)."""
    if type(ms) is not int or not 1 <= ms <= MAX_LOCK_TIMEOUT_MS:
        raise ValueError(f"lock_timeout_ms must be an integer from 1 to {MAX_LOCK_TIMEOUT_MS}")
    return ms


def open_db(url: str | Path) -> DB:
    url = str(url)
    if url.startswith(("postgresql://", "postgres://")):
        return PostgresDB(url)
    return SqliteDB(url[len("sqlite://"):] if url.startswith("sqlite://") else url)


def load_json(value, default):
    return json.loads(value) if value else default


def load_job(row: dict | None) -> dict | None:
    if row is None:
        return None
    job = dict(row)
    job["spec"] = json.loads(job["spec"])
    job["gpus"] = load_json(job.get("gpus"), [])
    job["placement"] = load_json(job.get("placement"), None)
    return job


def load_machine(row: dict | None) -> dict | None:
    if row is None:
        return None
    machine = dict(row)
    for key, default in (("labels", {}), ("profile", {}), ("policy", {}), ("free", None)):
        machine[key] = load_json(machine.get(key), default)
    machine.pop("token_hash", None)
    return machine
