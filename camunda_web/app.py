"""FastAPI Web App + Camunda 8 Orchestration Server for Spec2RTL."""

import asyncio
import os
import sys
import uuid
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from pyzeebe import ZeebeClient, create_insecure_channel

CAMUNDA_WEB_DIR = os.path.dirname(os.path.abspath(__file__))
if CAMUNDA_WEB_DIR not in sys.path:
    sys.path.insert(0, CAMUNDA_WEB_DIR)

from eda_env import setup_eda_path
from job_store import create_job, get_job, update_job
from worker import build_worker

ZEEBE_ADDRESS = os.environ.get("ZEEBE_ADDRESS", "localhost:26500")
OPERATE_URL = os.environ.get("OPERATE_URL", "http://localhost:8080")
BPMN_PATH = os.path.join(CAMUNDA_WEB_DIR, "spec2rtl_process.bpmn")
STATIC_DIR = os.path.join(CAMUNDA_WEB_DIR, "static")

_zeebe_client: Optional[ZeebeClient] = None
_worker_task: Optional[asyncio.Task] = None
_bpmn_deployed: bool = False


async def _ensure_bpmn_deployed() -> bool:
    global _bpmn_deployed
    if _bpmn_deployed:
        return True
    if not _zeebe_client:
        return False
    try:
        await _zeebe_client.deploy_resource(BPMN_PATH)
        _bpmn_deployed = True
        print(f"[Camunda] Deployed BPMN: {BPMN_PATH}")
        return True
    except Exception as exc:
        print(f"[Camunda] Waiting to deploy BPMN ({exc})")
        return False


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _zeebe_client, _worker_task
    setup_eda_path()

    channel = create_insecure_channel(grpc_address=ZEEBE_ADDRESS)
    _zeebe_client = ZeebeClient(channel)

    # Attempt BPMN deploy (will also retry on first request if Zeebe is still booting)
    await _ensure_bpmn_deployed()

    # Start Camunda ZeebeWorker in background
    worker = build_worker(ZEEBE_ADDRESS)
    _worker_task = asyncio.create_task(worker.work())

    yield

    if _worker_task:
        _worker_task.cancel()
        try:
            await _worker_task
        except asyncio.CancelledError:
            pass


app = FastAPI(title="Spec2RTL Camunda Web App", lifespan=lifespan)
os.makedirs(STATIC_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class GenerateRequest(BaseModel):
    prompt: str
    use_distilled: bool = False


@app.get("/", response_class=HTMLResponse)
async def index():
    index_path = os.path.join(STATIC_DIR, "index.html")
    with open(index_path, "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())


@app.get("/api/health")
async def health():
    tools = setup_eda_path()
    deployed = await _ensure_bpmn_deployed()
    return {
        "zeebe_address": ZEEBE_ADDRESS,
        "operate_url": OPERATE_URL,
        "bpmn_deployed": deployed,
        "tools": {k: bool(v) for k, v in tools.items()},
    }


@app.post("/api/generate")
async def start_generation(req: GenerateRequest):
    prompt = req.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt cannot be empty.")

    if not await _ensure_bpmn_deployed():
        raise HTTPException(
            status_code=503,
            detail="Camunda Zeebe is not ready yet. Make sure Docker Compose is running on localhost:26500.",
        )

    job_id = uuid.uuid4().hex[:10]
    create_job(job_id, prompt, use_distilled=req.use_distilled)

    try:
        res = await _zeebe_client.run_process(
            bpmn_process_id="spec2rtl_process",
            variables={
                "job_id": job_id,
                "prompt": prompt,
                "use_distilled": req.use_distilled,
                "rejected": False,
                "passed": False,
                "retry_count": 0,
            },
        )
        process_key = str(getattr(res, "process_instance_key", "") or res)
        update_job(job_id, process_instance_key=process_key, status="running")
    except Exception as exc:
        update_job(job_id, status="error", step_label=f"Camunda error: {exc}")
        raise HTTPException(status_code=500, detail=f"Failed to start Camunda process: {exc}")

    return {
        "job_id": job_id,
        "process_instance_key": process_key,
        "operate_url": OPERATE_URL,
    }


@app.get("/api/status/{job_id}")
async def get_status(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    job["operate_url"] = OPERATE_URL
    return job


@app.get("/api/download/{job_id}/{kind}")
async def download_artifact(job_id: str, kind: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    module_name = job.get("module_name") or "circuit"
    if kind == "verilog":
        code = job.get("verilog_code", "")
        return Response(
            content=code,
            media_type="text/plain; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{module_name}.v"'},
        )
    if kind == "testbench":
        code = job.get("testbench_code", "")
        return Response(
            content=code,
            media_type="text/plain; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="tb_{module_name}.v"'},
        )
    if kind == "svg":
        svg = job.get("logic_svg", "")
        return Response(
            content=svg,
            media_type="image/svg+xml",
            headers={"Content-Disposition": f'attachment; filename="{module_name}.svg"'},
        )
    if kind == "bdf":
        bdf_path = job.get("bdf_path", "")
        if not bdf_path or not os.path.exists(bdf_path):
            raise HTTPException(status_code=404, detail="BDF file not available.")
        return FileResponse(bdf_path, filename=os.path.basename(bdf_path))
    if kind == "vcd":
        vcd_path = job.get("vcd_path", "")
        if not vcd_path or not os.path.exists(vcd_path):
            raise HTTPException(status_code=404, detail="VCD file not available.")
        return FileResponse(vcd_path, filename=os.path.basename(vcd_path))

    raise HTTPException(status_code=400, detail="Invalid artifact kind.")
