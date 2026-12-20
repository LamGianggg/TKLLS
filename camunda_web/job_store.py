"""Persistent JSON-backed job store shared between Camunda workers, embedded BPMN, and FastAPI."""

import json
import os
import threading
import time
from typing import Any, Dict, List, Optional

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JOBS_DIR = os.path.join(BASE_DIR, "jobs")

_LOCK = threading.Lock()


def _get_jobs_dir() -> str:
    env_dir = os.environ.get("CAMUNDA_JOBS_DIR", "").strip()
    target = env_dir if env_dir else JOBS_DIR
    os.makedirs(target, exist_ok=True)
    return target


def _job_path(job_id: str) -> str:
    safe_id = "".join(c for c in str(job_id) if c.isalnum() or c in ("-", "_"))
    return os.path.join(_get_jobs_dir(), f"{safe_id}.json")


def create_job(job_id: str, prompt: str, use_distilled: bool = True, **extra: Any) -> Dict[str, Any]:
    now = time.time()
    data: Dict[str, Any] = {
        "job_id": job_id,
        "prompt": prompt,
        "use_distilled": use_distilled,
        "status": "queued",
        "current_step": "StartEvent_Prompt",
        "step_label": "Đang khởi tạo quy trình Spec2RTL BPMN...",
        "steps_history": [],
        "process_instance_key": None,
        "engine_mode": extra.get("engine_mode", "embedded_bpmn"),
        "backend_mode": extra.get("backend_mode", "auto"),
        "backend_resolved": extra.get("backend_resolved", ""),
        "remote_url": extra.get("remote_url", ""),
        "run_dir": "",
        "quartus_dir": "",
        "module_name": None,
        "category": None,
        "rejected": False,
        "rejected_reason": None,
        "passed": False,
        "retry_count": 0,
        "testbench_mode": "",
        "oracle_source": "",
        "verification_badge": "",
        "verification_warning": "",
        "ppa": None,
        "port_audit_passed": None,
        "example_ids": [],
        "elapsed_sec": None,
        "clarification_questions": [],
        "verilog_code": "",
        "testbench_code": "",
        "sim_log": "",
        "lint_report": "",
        "logic_svg": "",
        "logic_svg_error": "",
        "mermaid_block": "",
        "mermaid_fsm": "",
        "bdf_path": "",
        "vcd_path": "",
        "waveform_data": None,
        "rtl_path": "",
        "tb_path": "",
        "created_at": now,
        "updated_at": now,
    }
    for key, val in extra.items():
        if key not in ("api_key", "remote_api_key"):
            data[key] = val
    save_job(job_id, data)
    return data


def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    path = _job_path(job_id)
    with _LOCK:
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)


def save_job(job_id: str, data: Dict[str, Any]) -> None:
    path = _job_path(job_id)
    data["updated_at"] = time.time()
    with _LOCK:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


def update_job(job_id: str, **updates: Any) -> Dict[str, Any]:
    with _LOCK:
        path = _job_path(job_id)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        else:
            data = {"job_id": job_id, "steps_history": []}
        step_name = updates.get("current_step")
        if step_name and step_name not in data.get("steps_history", []):
            data.setdefault("steps_history", []).append(step_name)
        for k, v in updates.items():
            if k not in ("api_key", "remote_api_key"):
                data[k] = v
        data["updated_at"] = time.time()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return data


def list_jobs(limit: int = 20) -> List[Dict[str, Any]]:
    jobs_dir = _get_jobs_dir()
    entries: List[Dict[str, Any]] = []
    with _LOCK:
        try:
            filenames = [f for f in os.listdir(jobs_dir) if f.endswith(".json")]
        except OSError:
            return []
        for fname in filenames:
            fpath = os.path.join(jobs_dir, fname)
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    d = json.load(f)
            except Exception:
                continue
            prompt_text = str(d.get("prompt") or "").strip()
            entries.append({
                "job_id": d.get("job_id") or fname[:-5],
                "module_name": d.get("module_name"),
                "status": d.get("status"),
                "passed": bool(d.get("passed")),
                "engine_mode": d.get("engine_mode"),
                "backend_resolved": d.get("backend_resolved"),
                "verification_badge": d.get("verification_badge"),
                "retry_count": d.get("retry_count", 0),
                "elapsed_sec": d.get("elapsed_sec"),
                "created_at": d.get("created_at", 0),
                "updated_at": d.get("updated_at", 0),
                "prompt_preview": (prompt_text[:100] + "...") if len(prompt_text) > 100 else prompt_text,
            })
    entries.sort(key=lambda x: x.get("created_at") or 0, reverse=True)
    return entries[: max(1, int(limit))]
