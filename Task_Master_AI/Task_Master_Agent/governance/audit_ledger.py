"""Hash-chained JSONL audit ledger for tamper-evident local event history.

This detects edits/deletions within a retained chain but is not tamper-proof against
someone with full access to the Windows account and files. Production hardening will
add OS-level separation, backups and external hash checkpoints.
"""
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone

GENESIS = "0" * 64


class AuditLedger:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _last_hash(self) -> str:
        if not self.path.exists() or self.path.stat().st_size == 0:
            return GENESIS
        last = None
        with self.path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    last = json.loads(line)
        return last["entry_hash"] if last else GENESIS

    def append(self, actor: str, event_type: str, details: dict) -> dict:
        previous_hash = self._last_hash()
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "actor": actor,
            "event_type": event_type,
            "details": details,
            "previous_hash": previous_hash,
        }
        canonical = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        record["entry_hash"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        with self.path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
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
                    canonical = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
                    actual_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
                    if actual_hash != claimed_hash:
                        return False, f"Hash mismatch at line {line_number}."
                    previous_hash = claimed_hash
                except Exception as exc:
                    return False, f"Invalid ledger record at line {line_number}: {exc}"
        return True, "Audit ledger hash chain is valid."
