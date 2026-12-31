"""Hash-chained JSONL audit ledger for tamper-evident local event history.

This detects edits/deletions within a retained chain but is not tamper-proof against
someone with full access to the Windows account and files. Production hardening will
add OS-level separation, backups and external hash checkpoints.

Appends are serialised with an in-process lock plus an atomic lock file so two
concurrent writers cannot reuse the same previous hash.
"""
import hashlib
import json
import os
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

GENESIS = "0" * 64
_TAIL_CHUNK = 65_536
_LOCK_TIMEOUT_SECONDS = 10.0
_STALE_LOCK_SECONDS = 60.0

_THREAD_LOCKS: dict[str, threading.Lock] = {}
_THREAD_LOCKS_GUARD = threading.Lock()


@contextmanager
def _exclusive_lock(path: Path, timeout: float = _LOCK_TIMEOUT_SECONDS):
    key = str(path.resolve())
    with _THREAD_LOCKS_GUARD:
        thread_lock = _THREAD_LOCKS.setdefault(key, threading.Lock())
    if not thread_lock.acquire(timeout=timeout):
        raise TimeoutError(f"Timed out waiting for audit ledger lock: {path}")

    lock_path = path.with_name(path.name + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + timeout
    fd = None
    try:
        while True:
            try:
                fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(os.getpid()).encode("utf-8"))
                break
            except FileExistsError:
                try:
                    if time.time() - lock_path.stat().st_mtime > _STALE_LOCK_SECONDS:
                        lock_path.unlink(missing_ok=True)
                        continue
                except FileNotFoundError:
                    continue
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"Timed out waiting for audit ledger lock: {path}")
                time.sleep(0.02)
        yield
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
            try:
                lock_path.unlink(missing_ok=True)
            except OSError:
                pass
        thread_lock.release()


class AuditLedger:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _last_hash(self) -> str:
        """Return the hash of the last entry by reading only the file tail."""
        if not self.path.exists() or self.path.stat().st_size == 0:
            return GENESIS
        with self.path.open("rb") as handle:
            handle.seek(0, os.SEEK_END)
            size = handle.tell()
            position = size
            data = b""
            lines: list[bytes] = []
            while position > 0:
                read_size = min(_TAIL_CHUNK, position)
                position -= read_size
                handle.seek(position)
                data = handle.read(read_size) + data
                lines = [line for line in data.splitlines() if line.strip()]
                if len(lines) >= 2 or position == 0:
                    break
        if not lines:
            return GENESIS
        last = json.loads(lines[-1].decode("utf-8"))
        return last["entry_hash"]

    def append(self, actor: str, event_type: str, details: dict) -> dict:
        with _exclusive_lock(self.path):
            previous_hash = self._last_hash()
            record = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "actor": actor,
                "event_type": event_type,
                "details": details,
                "previous_hash": previous_hash,
            }
            canonical = json.dumps(
                record, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            )
            record["entry_hash"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            with self.path.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
        return record

    def verify(self) -> tuple[bool, str]:
        previous_hash = GENESIS
        if not self.path.exists():
            return True, "Ledger does not exist yet; no events to verify."
        with self.path.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                    claimed_hash = record.pop("entry_hash")
                    if record.get("previous_hash") != previous_hash:
                        return False, f"Broken hash link at line {line_number}."
                    canonical = json.dumps(
                        record, sort_keys=True, separators=(",", ":"), ensure_ascii=False
                    )
                    actual_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
                    if actual_hash != claimed_hash:
                        return False, f"Hash mismatch at line {line_number}."
                    previous_hash = claimed_hash
                except Exception as exc:
                    return False, f"Invalid ledger record at line {line_number}: {exc}"
        return True, "Audit ledger hash chain is valid."
