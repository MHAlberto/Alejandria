import json
import time

from .core import Conflict, book, check_id, db, identifier, notify, one, rows


def unpack(row):
    return {**row, "params": json.loads(row["params"])}


def log(conn, job_id, message):
    conn.execute("INSERT INTO job_logs(job,message,created) VALUES (?,?,?)",
                 (job_id, message, time.time()))


def enqueue_in(conn, book_id, kind, params, total):
    job_id = identifier()
    now = time.time()
    conn.execute(
        "INSERT INTO jobs(id,book,kind,params,state,total,created,updated) VALUES (?,?,?,?,?,?,?,?)",
        (job_id, book_id, kind, json.dumps(params), "queued", total, now, now),
    )
    log(conn, job_id, "Trabajo en cola")
    return unpack(one(conn, "SELECT * FROM jobs WHERE id=?", (job_id,)))


def enqueue(book_id, kind, params, total):
    book(book_id)
    with db(write=True) as conn:
        return enqueue_in(conn, book_id, kind, params, total)


def get_job(job_id):
    with db() as conn:
        return unpack(one(conn, "SELECT * FROM jobs WHERE id=?", (check_id(job_id),)))


def list_jobs(book_id=None, limit=100, offset=0):
    with db() as conn:
        return [unpack(row) for row in rows(conn, "SELECT * FROM jobs WHERE (? IS NULL OR book=?) "
                                          "ORDER BY created DESC LIMIT ? OFFSET ?",
                                          (book_id, book_id, limit, offset))]


def get_logs(job_id):
    get_job(job_id)
    with db() as conn:
        return rows(conn, "SELECT * FROM job_logs WHERE job=? ORDER BY id", (job_id,))


def claim(kinds, owner, ttl=240):
    now = time.time()
    placeholders = ",".join("?" for _ in kinds)
    with db(write=True) as conn:
        row = conn.execute(
            f"SELECT * FROM jobs WHERE kind IN ({placeholders}) AND "
            "(state='queued' OR (state='running' AND lease<?)) ORDER BY created LIMIT 1",
            (*kinds, now),
        ).fetchone()
        if not row:
            return None
        conn.execute("UPDATE jobs SET state='running',owner=?,lease=?,updated=?,error=NULL WHERE id=?",
                     (owner, now + ttl, now, row["id"]))
        log(conn, row["id"], "Trabajo recuperado" if row["state"] == "running" else "Trabajo iniciado")
        return unpack(one(conn, "SELECT * FROM jobs WHERE id=?", (row["id"],)))


def checkpoint(job_id, owner, ttl, progress=None, message=None):
    now = time.time()
    with db(write=True) as conn:
        changed = conn.execute("UPDATE jobs SET progress=COALESCE(?,progress),lease=?,updated=? "
                               "WHERE id=? AND owner=? AND state='running'",
                               (progress, now + ttl, now, job_id, owner)).rowcount
        if not changed:
            raise Conflict("La ejecución ya no tiene la concesión del trabajo")
        if message:
            log(conn, job_id, message)


def finish(job, owner, error=None):
    with db(write=True) as conn:
        changed = conn.execute("UPDATE jobs SET state=?,progress=CASE WHEN ? IS NULL THEN total ELSE progress END,"
                               "error=?,owner=NULL,lease=NULL,updated=? WHERE id=? AND owner=? AND state='running'",
                               ("failed" if error else "completed", error, error, time.time(), job["id"], owner))
        if changed.rowcount:
            message = f"Error de {job['kind']}: {error}" if error else f"Trabajo {job['kind']} completado"
            log(conn, job["id"], message)
            notify(conn, job["book"], message)


def change_state(job_id, action):
    with db(write=True) as conn:
        row = one(conn, "SELECT * FROM jobs WHERE id=?", (check_id(job_id),))
        # A running job keeps its lease until the old process has left its current step.
        if action == "cancel" and row["state"] in {"queued", "running"}:
            state = "cancelled"
        elif action == "retry" and row["state"] in {"failed", "cancelled"}:
            if row["lease"] and row["lease"] > time.time():
                raise Conflict("El worker aún está cerrando el paso actual")
            state = "queued"
        else:
            raise Conflict("El estado del trabajo no admite esta acción")
        conn.execute("UPDATE jobs SET state=?,updated=?,error=NULL WHERE id=?", (state, time.time(), job_id))
        log(conn, job_id, "Trabajo cancelado" if state == "cancelled" else "Trabajo puesto de nuevo en cola")
        return unpack(one(conn, "SELECT * FROM jobs WHERE id=?", (job_id,)))


def release(job_id, owner):
    with db(write=True) as conn:
        conn.execute("UPDATE jobs SET owner=NULL,lease=NULL WHERE id=? AND owner=? AND state='cancelled'",
                     (job_id, owner))
