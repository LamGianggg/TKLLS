"""FastAPI Web App + Camunda 8 Orchestration Server for Spec2RTL."""

import asyncio
import io
import os
import sys
import uuid
import zipfile
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from pyzeebe import ZeebeClient, create_insecure_channel

CAMUNDA_WEB_DIR = os.path.dirname(os.path.abspath(__file__))
if CAMUNDA_WEB_DIR not in sys.path:
    sys.path.insert(0, CAMUNDA_WEB_DIR)

from eda_env import setup_eda_path
from job_store import create_job, get_job, update_job
from worker import (
    _sync_analyze_spec,
    _sync_generate_diagrams,
    _sync_generate_verilog,
    _sync_reflection_repair,
    _sync_verify_eda,
    build_worker,
)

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


@app.post("/api/upload-spec")
async def upload_spec_file(file: UploadFile = File(...)):
    filename = file.filename or "spec.txt"
    ext = os.path.splitext(filename)[1].lower()
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="File rỗng, không có nội dung.")
    if len(data) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File quá lớn (tối đa 10 MB).")

    text = ""
    try:
        if ext == ".pdf":
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(data))
            pages = [(page.extract_text() or "").strip() for page in reader.pages]
            text = "\n\n".join(p for p in pages if p)
        elif ext == ".docx":
            from docx import Document

            doc = Document(io.BytesIO(data))
            parts = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    cells = [c.text.strip() for c in row.cells if c.text and c.text.strip()]
                    if cells:
                        parts.append(" | ".join(cells))
            text = "\n".join(parts)
        else:
            if b"\x00" in data[:4096]:
                raise HTTPException(status_code=400, detail=f"Định dạng '{ext or 'binary'}' không phải file văn bản.")
            text = data.decode("utf-8", errors="replace").strip()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Không đọc được file '{filename}': {exc}")

    if not text.strip():
        raise HTTPException(status_code=400, detail=f"Không trích xuất được chữ từ file '{filename}'.")

    return {"filename": filename, "text": text}


async def _run_local_pipeline(job_id: str, prompt: str, use_distilled: bool) -> None:
    """Fallback local execution mirroring the BPMN flow when Camunda Zeebe is offline."""
    try:
        r1 = await asyncio.to_thread(_sync_analyze_spec, job_id, prompt)
        if r1.get("rejected"):
            return

        r2 = await asyncio.to_thread(
            _sync_generate_verilog,
            job_id,
            r1["spec_path"],
            r1["module_name"],
            r1["category"],
            use_distilled,
        )

        retry_count = 0
        r3 = {"passed": False, "sim_stage": "sim", "sim_log": ""}
        while True:
            r3 = await asyncio.to_thread(
                _sync_verify_eda, job_id, r2["rtl_path"], r2["tb_path"], r2["tb_module"]
            )
            if r3.get("passed") or retry_count >= 3:
                break
            r_rep = await asyncio.to_thread(
                _sync_reflection_repair,
                job_id,
                r2["rtl_path"],
                r2["tb_path"],
                r2["tb_module"],
                r3.get("sim_stage", "sim"),
                r3.get("sim_log", ""),
                retry_count,
            )
            retry_count = r_rep.get("retry_count", retry_count + 1)

        await asyncio.to_thread(
            _sync_generate_diagrams,
            job_id,
            r2["rtl_path"],
            r2["module_name"],
            bool(r3.get("passed")),
            r2["tb_path"],
        )
    except Exception as exc:
        update_job(job_id, status="error", step_label=f"Local pipeline error: {exc}")


@app.post("/api/generate")
async def start_generation(req: GenerateRequest):
    prompt = req.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt cannot be empty.")

    job_id = uuid.uuid4().hex[:10]
    create_job(job_id, prompt, use_distilled=req.use_distilled)

    if await _ensure_bpmn_deployed():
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
            return {
                "job_id": job_id,
                "process_instance_key": process_key,
                "operate_url": OPERATE_URL,
            }
        except Exception:
            pass

    update_job(job_id, process_instance_key="local-cli", status="running")
    asyncio.create_task(_run_local_pipeline(job_id, prompt, req.use_distilled))
    return {
        "job_id": job_id,
        "process_instance_key": "local-cli",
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
    if kind == "all":
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            if job.get("verilog_code"):
                zf.writestr(f"src/{module_name}.v", job["verilog_code"])
            if job.get("testbench_code"):
                zf.writestr(f"sim/tb_{module_name}.v", job["testbench_code"])
            if job.get("logic_svg"):
                zf.writestr(f"diagram/{module_name}.svg", job["logic_svg"])
            vcd_path = job.get("vcd_path", "")
            if vcd_path and os.path.exists(vcd_path):
                zf.write(vcd_path, f"sim/{os.path.basename(vcd_path)}")
            quartus_dir = ""
            bdf_path = job.get("bdf_path", "")
            if bdf_path and os.path.exists(bdf_path):
                quartus_dir = os.path.dirname(bdf_path)
            else:
                candidate = os.path.abspath(os.path.join(CAMUNDA_WEB_DIR, "..", "quartus", module_name))
                if os.path.isdir(candidate):
                    quartus_dir = candidate
            if quartus_dir and os.path.isdir(quartus_dir):
                for root, _, files in os.walk(quartus_dir):
                    for fname in files:
                        fpath = os.path.join(root, fname)
                        rel = os.path.relpath(fpath, quartus_dir)
                        zf.write(fpath, f"quartus/{module_name}/{rel}")
        return Response(
            content=buf.getvalue(),
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{module_name}_bundle.zip"'},
        )

    raise HTTPException(status_code=400, detail="Invalid artifact kind.")
