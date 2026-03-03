"""
Observability - Logging, Metrics, and History

Comprehensive observability for UNI execution.
"""

import json
import sqlite3
import time
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class ExecutionMetrics:
    """Metrics for a single execution."""

    document_id: str
    start_time: float
    end_time: float
    latency_ms: float
    tokens_input: int = 0
    tokens_output: int = 0
    constraints_total: int = 0
    constraints_passed: int = 0
    provider: str = "unknown"
    success: bool = True
    error: Optional[str] = None


@dataclass
class ExecutionRecord:
    """Full execution record."""

    id: str
    timestamp: str
    document_id: str
    document_content: str
    result: Dict[str, Any]
    metrics: ExecutionMetrics


class MetricsCollector:
    """Collect and report execution metrics."""

    def __init__(self):
        self.executions: List[ExecutionMetrics] = []

    def record(self, metrics: ExecutionMetrics):
        """Record execution metrics."""
        self.executions.append(metrics)

    def get_summary(self) -> Dict[str, Any]:
        """Get summary statistics."""
        if not self.executions:
            return {"total": 0}

        total = len(self.executions)
        successful = sum(1 for e in self.executions if e.success)
        latencies = [e.latency_ms for e in self.executions]

        return {
            "total": total,
            "successful": successful,
            "failed": total - successful,
            "success_rate": successful / total,
            "avg_latency_ms": sum(latencies) / len(latencies),
            "min_latency_ms": min(latencies),
            "max_latency_ms": max(latencies),
            "total_constraints_checked": sum(
                e.constraints_total for e in self.executions
            ),
            "total_constraints_passed": sum(
                e.constraints_passed for e in self.executions
            ),
        }

    def get_provider_breakdown(self) -> Dict[str, Dict[str, Any]]:
        """Get metrics breakdown by provider."""
        by_provider: Dict[str, List[ExecutionMetrics]] = {}

        for e in self.executions:
            if e.provider not in by_provider:
                by_provider[e.provider] = []
            by_provider[e.provider].append(e)

        return {
            provider: {
                "count": len(metrics),
                "avg_latency_ms": sum(m.latency_ms for m in metrics) / len(metrics),
                "success_rate": sum(1 for m in metrics if m.success) / len(metrics),
            }
            for provider, metrics in by_provider.items()
        }


class ExecutionHistory:
    """Persistent execution history storage."""

    def __init__(self, db_path: str = "~/.uni/history.db"):
        self.db_path = Path(db_path).expanduser()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        """Initialize SQLite database."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS executions (
                    id TEXT PRIMARY KEY,
                    timestamp TEXT,
                    document_id TEXT,
                    document_content TEXT,
                    result TEXT,
                    latency_ms REAL,
                    tokens_input INTEGER,
                    tokens_output INTEGER,
                    constraints_total INTEGER,
                    constraints_passed INTEGER,
                    provider TEXT,
                    success BOOLEAN,
                    error TEXT
                )
            """)
            conn.commit()

    def save(self, record: ExecutionRecord):
        """Save execution record."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO executions
                (id, timestamp, document_id, document_content, result, latency_ms,
                 tokens_input, tokens_output, constraints_total, constraints_passed,
                 provider, success, error)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.id,
                    record.timestamp,
                    record.document_id,
                    record.document_content,
                    json.dumps(record.result),
                    record.metrics.latency_ms,
                    record.metrics.tokens_input,
                    record.metrics.tokens_output,
                    record.metrics.constraints_total,
                    record.metrics.constraints_passed,
                    record.metrics.provider,
                    record.metrics.success,
                    record.metrics.error,
                ),
            )
            conn.commit()

    def get_recent(self, limit: int = 10) -> List[ExecutionRecord]:
        """Get recent executions."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT * FROM executions ORDER BY timestamp DESC LIMIT ?",
                (limit,),
            )
            rows = cursor.fetchall()

        records = []
        for row in rows:
            metrics = ExecutionMetrics(
                document_id=row[2],
                start_time=0,
                end_time=0,
                latency_ms=row[5],
                tokens_input=row[6],
                tokens_output=row[7],
                constraints_total=row[8],
                constraints_passed=row[9],
                provider=row[10],
                success=bool(row[11]),
                error=row[12],
            )
            records.append(
                ExecutionRecord(
                    id=row[0],
                    timestamp=row[1],
                    document_id=row[2],
                    document_content=row[3],
                    result=json.loads(row[4]),
                    metrics=metrics,
                )
            )

        return records

    def get_stats(self) -> Dict[str, Any]:
        """Get database statistics."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT COUNT(*), AVG(latency_ms) FROM executions")
            total, avg_latency = cursor.fetchone()

            cursor = conn.execute("SELECT COUNT(*) FROM executions WHERE success = 1")
            successful = cursor.fetchone()[0]

        return {
            "total_executions": total,
            "successful": successful,
            "failed": total - successful if total else 0,
            "avg_latency_ms": avg_latency or 0,
        }


class UniLogger:
    """Structured logging for UNI."""

    LEVELS = {
        "DEBUG": 0,
        "INFO": 1,
        "WARN": 2,
        "ERROR": 3,
    }

    def __init__(self, level: str = "INFO", log_file: Optional[str] = None):
        self.level = self.LEVELS.get(level, 1)
        self.log_file = log_file

    def _log(self, level: str, message: str, **kwargs):
        """Internal log method."""
        if self.LEVELS.get(level, 1) < self.level:
            return

        timestamp = datetime.now().isoformat()
        log_entry = {
            "timestamp": timestamp,
            "level": level,
            "message": message,
            **kwargs,
        }

        # Console output
        emoji = {
            "DEBUG": "🔍",
            "INFO": "ℹ️",
            "WARN": "⚠️",
            "ERROR": "❌",
        }.get(level, "•")

        print(f"{emoji} [{timestamp}] {level}: {message}")

        # File output
        if self.log_file:
            with open(self.log_file, "a") as f:
                f.write(json.dumps(log_entry) + "\n")

    def debug(self, message: str, **kwargs):
        self._log("DEBUG", message, **kwargs)

    def info(self, message: str, **kwargs):
        self._log("INFO", message, **kwargs)

    def warn(self, message: str, **kwargs):
        self._log("WARN", message, **kwargs)

    def error(self, message: str, **kwargs):
        self._log("ERROR", message, **kwargs)


class ConstraintVisualizer:
    """Visualize constraint evaluation results."""

    @staticmethod
    def visualize_text(reports: List[Any]) -> str:
        """Create text visualization of constraints."""
        lines = ["\n📊 Constraint Report:", "=" * 50]

        for report in reports:
            symbol = "✅" if report.status == "pass" else "❌"
            lines.append(f"{symbol} {report.id}: {report.evidence}")

        passed = sum(1 for r in reports if r.status == "pass")
        total = len(reports)
        lines.append("=" * 50)
        lines.append(f"Total: {passed}/{total} passed ({passed / total * 100:.1f}%)")

        return "\n".join(lines)

    @staticmethod
    def visualize_json(reports: List[Any]) -> Dict[str, Any]:
        """Create JSON representation of constraints."""
        return {
            "total": len(reports),
            "passed": sum(1 for r in reports if r.status == "pass"),
            "failed": sum(1 for r in reports if r.status == "fail"),
            "constraints": [
                {
                    "id": r.id,
                    "status": r.status,
                    "evidence": r.evidence,
                }
                for r in reports
            ],
        }

    @staticmethod
    def visualize_html(reports: List[Any]) -> str:
        """Create HTML visualization of constraints."""
        html = ["<div class='constraint-report'>"]

        for report in reports:
            status_class = "pass" if report.status == "pass" else "fail"
            html.append(
                f"<div class='constraint {status_class}'>"
                f"<span class='id'>{report.id}</span>: "
                f"<span class='evidence'>{report.evidence}</span>"
                f"</div>"
            )

        html.append("</div>")
        return "\n".join(html)
