"""Persistent JSON-backed job store shared between Camunda workers and FastAPI."""

import json
import os
import threading
import time
from typing import Any, Dict, Optional

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JOBS_DIR = os.path.join(BASE_DIR, "jobs")
os.makedirs(JOBS_DIR, exist_ok=True)

_LOCK = threading.Lock()


def _job_path(job_id: str) -> str:
    safe_id = "".join(c for c in str(job_id) if c.isalnum() or c in ("-", "_"))
    return os.path.join(JOBS_DIR, f"{safe_id}.json")


def create_job(job_id: str, prompt: str, use_distilled: bool = False) -> Dict[str, Any]:
    data = {
        "job_id": job_id,
        "prompt": prompt,
        "use_distilled": use_distilled,
        "status": "queued",
        "current_step": "StartEvent_Prompt",
        "step_label": "Starting Camunda BPMN Process...",
        "steps_history": [],
        "process_instance_key": None,
        "module_name": None,
        "category": None,
        "rejected": False,
        "rejected_reason": None,
        "passed": False,
        "retry_count": 0,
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
        "created_at": time.time(),
        "updated_at": time.time(),
    }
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
        data.update(updates)
        data["updated_at"] = time.time()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return data
