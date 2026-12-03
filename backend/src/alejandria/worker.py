import json
import logging
import signal
import sqlite3
import sys
import time

from . import core, documents, jobs, publishing

logger = logging.getLogger(__name__)


def main():
    group = sys.argv[1] if len(sys.argv) > 1 else "ocr"
    kinds = ("ocr", "preprocess") if group == "ocr" else ("export",)
    ttl = max(240, documents.ENGINE_TIMEOUT + 60) if group == "ocr" else 960
    owner = core.identifier()
    stopping = False

    def stop(*_):
        nonlocal stopping
        stopping = True

    for name in (signal.SIGINT, signal.SIGTERM):
        signal.signal(name, stop)
    while not stopping:
        try:
            job = jobs.claim(kinds, owner, ttl)
        except sqlite3.OperationalError as exc:
            if exc.sqlite_errorcode not in {sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED}:
                raise
            time.sleep(0.75)
            continue
        if not job:
            time.sleep(0.75)
            continue
        try:
            if job["kind"] == "export":
                publishing.run_export(job, owner, ttl)
            else:
                documents.run_processing(job, owner, ttl)
            jobs.finish(job, owner)
            print(json.dumps({"job": job["id"], "event": "worker.finished"}))
        except Exception as exc:
            logger.exception("Trabajo fallido %s", job["id"])
            jobs.finish(job, owner, f"{type(exc).__name__}: {str(exc)[:800]}")
        finally:
            jobs.release(job["id"], owner)


if __name__ == "__main__":
    main()
