"""SQLite registry for confidential document issuance and leak investigation audits."""

from __future__ import annotations

import hashlib
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator


@dataclass(frozen=True)
class IssuanceRecord:
    issue_id: int
    short_tag: str
    recipient_name: str
    recipient_email: str
    department: str
    document_name: str
    document_sha256: str
    method: str
    strength: float
    psnr_db: float
    ssim: float
    created_at: str
    notes: str


@dataclass(frozen=True)
class AuditRecord:
    audit_id: int
    timestamp: str
    suspected_file: str
    matched_issue_id: int | None
    extracted_tag: str | None
    verified: bool
    rs_errors_corrected: int
    confidence: float
    details: str


class LeakRegistry:
    """Persistent SQLite registry mapping watermark issue IDs to recipients."""

    def __init__(self, db_path: str | Path = "data/stegotrace.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS issuances (
                    issue_id        INTEGER PRIMARY KEY AUTOINCREMENT,
                    short_tag       TEXT NOT NULL,
                    recipient_name  TEXT NOT NULL,
                    recipient_email TEXT NOT NULL,
                    department      TEXT NOT NULL DEFAULT '',
                    document_name   TEXT NOT NULL,
                    document_sha256 TEXT NOT NULL,
                    method          TEXT NOT NULL DEFAULT 'DWT-DCT',
                    strength        REAL NOT NULL DEFAULT 32.0,
                    psnr_db         REAL NOT NULL DEFAULT 0.0,
                    ssim            REAL NOT NULL DEFAULT 0.0,
                    created_at      TEXT NOT NULL,
                    notes           TEXT NOT NULL DEFAULT ''
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS leak_audits (
                    audit_id            INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp           TEXT NOT NULL,
                    suspected_file      TEXT NOT NULL,
                    matched_issue_id    INTEGER,
                    extracted_tag       TEXT,
                    verified            INTEGER NOT NULL,
                    rs_errors_corrected INTEGER NOT NULL DEFAULT 0,
                    confidence          REAL NOT NULL DEFAULT 0.0,
                    details             TEXT NOT NULL DEFAULT ''
                )
                """
            )

    def reserve_issue_id(
        self,
        short_tag: str,
        recipient_name: str,
        recipient_email: str,
        document_name: str,
        document_bytes: bytes,
        department: str = "",
        method: str = "DWT-DCT",
        strength: float = 32.0,
        notes: str = "",
    ) -> int:
        """Insert a new distribution record and return its unique uint32 issue_id."""
        doc_sha = hashlib.sha256(document_bytes).hexdigest()[:16]
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO issuances (
                    short_tag, recipient_name, recipient_email, department,
                    document_name, document_sha256, method, strength, created_at, notes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    short_tag,
                    recipient_name,
                    recipient_email,
                    department,
                    document_name,
                    doc_sha,
                    method,
                    strength,
                    now,
                    notes,
                ),
            )
            assert cur.lastrowid is not None
            return int(cur.lastrowid)

    def update_quality_metrics(self, issue_id: int, psnr_db: float, ssim: float) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE issuances SET psnr_db = ?, ssim = ? WHERE issue_id = ?",
                (psnr_db, ssim, issue_id),
            )

    def lookup_issue(self, issue_id: int) -> IssuanceRecord | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM issuances WHERE issue_id = ?", (issue_id,)
            ).fetchone()
        if row is None:
            return None
        return IssuanceRecord(**dict(row))

    def list_issuances(self, limit: int = 200) -> list[IssuanceRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM issuances ORDER BY issue_id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [IssuanceRecord(**dict(r)) for r in rows]

    def log_audit(
        self,
        suspected_file: str,
        matched_issue_id: int | None,
        extracted_tag: str | None,
        verified: bool,
        rs_errors_corrected: int,
        confidence: float,
        details: str,
    ) -> int:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO leak_audits (
                    timestamp, suspected_file, matched_issue_id, extracted_tag,
                    verified, rs_errors_corrected, confidence, details
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    now,
                    suspected_file,
                    matched_issue_id,
                    extracted_tag,
                    1 if verified else 0,
                    rs_errors_corrected,
                    confidence,
                    details,
                ),
            )
            assert cur.lastrowid is not None
            return int(cur.lastrowid)

    def list_audits(self, limit: int = 100) -> list[AuditRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM leak_audits ORDER BY audit_id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [
            AuditRecord(
                audit_id=r["audit_id"],
                timestamp=r["timestamp"],
                suspected_file=r["suspected_file"],
                matched_issue_id=r["matched_issue_id"],
                extracted_tag=r["extracted_tag"],
                verified=bool(r["verified"]),
                rs_errors_corrected=r["rs_errors_corrected"],
                confidence=r["confidence"],
                details=r["details"],
            )
            for r in rows
        ]

    def clear_all(self) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM issuances")
            conn.execute("DELETE FROM leak_audits")
