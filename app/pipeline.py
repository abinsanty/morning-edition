import json
import os
import threading
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .ipp import submit_pdf
from .report_pdf import create_pdf
from .research import create_report


class RunManager:
    def __init__(self):
        self.lock = threading.Lock()
        self.state_lock = threading.Lock()
        self.active = False
        self.latest: dict = {"status": "idle"}

    def run(self) -> dict:
        if not self.lock.acquire(blocking=False):
            return {"status": "skipped", "reason": "A run is already in progress"}
        self.active = True
        timezone = os.getenv("TIMEZONE", "America/New_York")
        now = datetime.now(ZoneInfo(timezone))
        run_id = str(uuid.uuid4())
        data_dir = Path(os.getenv("DATA_DIR", "/data"))
        run_dir = data_dir / now.strftime("%Y-%m-%d")
        record = {"run_id": run_id, "started_at": now.isoformat(), "edition_date": now.strftime("%Y-%m-%d"), "status": "running"}
        try:
            run_dir.mkdir(parents=True, exist_ok=True)
            self._save(record, run_dir)
            report, response_id = create_report()
            (run_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
            pdf_path = run_dir / f"Morning_Edition_{report['edition_date']}.pdf"
            pdf_check = create_pdf(report, str(pdf_path))
            record.update({"response_id": response_id, "pdf": str(pdf_path), "pdf_check": pdf_check})
            if os.getenv("PRINT_ENABLED", "false").lower() == "true":
                printer_uri = os.getenv("PRINTER_IPP_URI", "").strip()
                if not printer_uri:
                    raise RuntimeError("PRINT_ENABLED is true but PRINTER_IPP_URI is empty")
                record["print"] = submit_pdf(pdf_path.read_bytes(), printer_uri)
                record["print_status"] = "submitted"
            else:
                record["print_status"] = "disabled"
            record["status"] = "succeeded"
        except Exception as exc:
            record.update({"status": "failed", "error": f"{type(exc).__name__}: {exc}"})
        finally:
            record["finished_at"] = datetime.now(ZoneInfo(timezone)).isoformat()
            try:
                self._save(record, run_dir)
            except Exception as exc:
                record["history_error"] = f"{type(exc).__name__}: {exc}"
            with self.state_lock:
                self.latest = record
            self.active = False
            self.lock.release()
        return record

    def _save(self, record: dict, run_dir: Path):
        history_path = Path(os.getenv("DATA_DIR", "/data")) / "run-history.json"
        try:
            history = json.loads(history_path.read_text(encoding="utf-8")) if history_path.exists() else []
        except (json.JSONDecodeError, OSError):
            history = []
        history = [item for item in history if item.get("run_id") != record["run_id"]]
        history.insert(0, record)
        history = history[:100]
        temporary = history_path.with_suffix(".tmp")
        temporary.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(history_path)
        (run_dir / "run.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
