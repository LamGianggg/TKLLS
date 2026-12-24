"""Camunda 8 (Zeebe) Job Workers bridging BPMN tasks to the Spec2RTL pipeline."""

import asyncio
import os
import re
import sys
from typing import Any, Dict

from pyzeebe import ZeebeWorker, create_insecure_channel

CAMUNDA_WEB_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(CAMUNDA_WEB_DIR, ".."))
AGENT_DIR = os.path.join(PROJECT_ROOT, "agent")

for p in (PROJECT_ROOT, AGENT_DIR, CAMUNDA_WEB_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from eda_env import setup_eda_path
from diagram_gen import generate_logic_svg, generate_mermaid_block, generate_mermaid_fsm
from job_store import update_job
from vcd_parser import find_vcd_path, parse_vcd

from spec_analyzer import SpecAnalyzer
from rtl_generator import RTLGenerator, RTLPortEnforcer
from tb_generator import TBGenerator
from verilog_linter import VerilogLinter
from simulator import EDASimulator
from reflection_loop import ReflectionAgent
from run_spec2rtl import setup_quartus_and_bdf, get_circuit_quartus_dir, _extract_verilog_code


def _read_text(path: str) -> str:
    if path and os.path.exists(path):
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    return ""


def _sync_analyze_spec(job_id: str, prompt: str) -> Dict[str, Any]:
    update_job(
        job_id,
        status="running",
        current_step="Task_AnalyzeSpec",
        step_label="Analyzing specification & Domain Guard...",
    )
    specs_dir = os.path.join(PROJECT_ROOT, "specs")
    os.makedirs(specs_dir, exist_ok=True)
    spec_path = os.path.join(specs_dir, f"web_{job_id}.txt")
    with open(spec_path, "w", encoding="utf-8") as f:
        f.write(prompt.strip() + "\n")

    analyzer = SpecAnalyzer(spec_path)
    category = analyzer.classify_system()
    module_name = analyzer.extract_module_name()
    is_unsup, domain_cat, reject_reason = analyzer.check_unsupported_domain()

    if is_unsup:
        update_job(
            job_id,
            status="rejected",
            current_step="EndEvent_Rejected",
            step_label=f"Rejected ({domain_cat})",
            rejected=True,
            rejected_reason=reject_reason,
            module_name=module_name,
            category=domain_cat,
        )
        return {
            "rejected": True,
            "rejected_reason": reject_reason,
            "module_name": module_name,
            "category": domain_cat,
            "spec_path": spec_path,
        }

    if category == "SOC_AI" or analyzer.is_30_percent_architecture():
        reason = "Complex SoC/AI architecture (30% boundary) cannot be generated monolithically in one prompt."
        update_job(
            job_id,
            status="rejected",
            current_step="EndEvent_Rejected",
            step_label="Rejected (Architectural Boundary)",
            rejected=True,
            rejected_reason=reason,
            module_name=module_name,
            category="SOC_AI",
        )
        return {
            "rejected": True,
            "rejected_reason": reason,
            "module_name": module_name,
            "category": "SOC_AI",
            "spec_path": spec_path,
        }

    update_job(job_id, module_name=module_name, category=category, rejected=False)
    return {
        "rejected": False,
        "rejected_reason": "",
        "module_name": module_name,
        "category": category,
        "spec_path": spec_path,
    }


def _sync_generate_verilog(
    job_id: str, spec_path: str, module_name: str, category: str, use_distilled: bool = False
) -> Dict[str, Any]:
    update_job(
        job_id,
        current_step="Task_GenerateVerilog",
        step_label="Generating Verilog RTL & Self-Checking Testbench...",
    )
    src_dir = os.path.join(PROJECT_ROOT, "src")
    sim_dir = os.path.join(PROJECT_ROOT, "sim")
    os.makedirs(src_dir, exist_ok=True)
    os.makedirs(sim_dir, exist_ok=True)

    rtl_gen = RTLGenerator(src_dir)
    tb_gen = TBGenerator(sim_dir)
    prompt_text = _read_text(spec_path)

    template_map = {
        "VENDING": ("vending_machine", rtl_gen.generate_vending_machine, tb_gen.generate_vending_tb),
        "ELEVATOR": ("elevator_controller", rtl_gen.generate_elevator_controller, tb_gen.generate_elevator_tb),
        "TRAFFIC": ("traffic_light", rtl_gen.generate_traffic_light, tb_gen.generate_traffic_tb),
    }

    if category in template_map:
        mod_base, fn_rtl, fn_tb = template_map[category]
        rtl_path = os.path.join(src_dir, f"{mod_base}.v")
        tb_path = os.path.join(sim_dir, f"tb_{mod_base}.v")
        fn_rtl(prompt_text)
        fn_tb()
        actual_module = mod_base
    else:
        rtl_path = os.path.join(src_dir, f"{module_name}.v")
        ai_rtl = None
        if use_distilled:
            try:
                from models.run_inference import generate_verilog

                raw_ai = generate_verilog(prompt_text, use_rag=True)
                ai_rtl = _extract_verilog_code(raw_ai)
                if ai_rtl:
                    ports = SpecAnalyzer(spec_path).extract_ports()
                    if ports:
                        ai_rtl = RTLPortEnforcer.enforce(ai_rtl, ports)
                    ai_rtl = VerilogLinter.sanitize_verilog_code(ai_rtl)
                    with open(rtl_path, "w", encoding="utf-8") as f:
                        f.write(ai_rtl)
            except Exception:
                ai_rtl = None

        if not ai_rtl:
            _, rtl_path = rtl_gen.generate_from_spec(prompt_text, spec_path)

        _, tb_path = tb_gen.generate_tb_from_spec(prompt_text, rtl_path, spec_path)
        actual_module = module_name

    # Sync actual module name from generated Verilog
    rtl_code = _read_text(rtl_path)
    clean_rtl = re.sub(r"//.*", "", rtl_code)
    m_mod = re.search(r"\bmodule\s+([A-Za-z0-9_]+)", clean_rtl)
    if m_mod and not m_mod.group(1).startswith("tb_"):
        actual_module = m_mod.group(1)

    tb_code = _read_text(tb_path)
    clean_tb = re.sub(r"//.*", "", tb_code)
    m_tb = re.search(r"\bmodule\s+([A-Za-z0-9_]+)", clean_tb)
    tb_module = m_tb.group(1) if m_tb else f"tb_{actual_module}"

    update_job(
        job_id,
        module_name=actual_module,
        rtl_path=rtl_path,
        tb_path=tb_path,
        verilog_code=rtl_code,
        testbench_code=tb_code,
    )
    return {
        "rtl_path": rtl_path,
        "tb_path": tb_path,
        "module_name": actual_module,
        "tb_module": tb_module,
        "retry_count": 0,
    }


def _sync_verify_eda(job_id: str, rtl_path: str, tb_path: str, tb_module: str) -> Dict[str, Any]:
    setup_eda_path()
    update_job(
        job_id,
        current_step="Task_VerifyEDA",
        step_label="Running AST Linter & EDA Simulation...",
    )
    for fpath in (rtl_path, tb_path):
        if fpath and os.path.exists(fpath):
            VerilogLinter.sanitize_file(fpath)

    lint_res = VerilogLinter.lint_file(rtl_path) if rtl_path and os.path.exists(rtl_path) else (True, [])
    lint_report = str(lint_res)

    sim_dir = os.path.join(PROJECT_ROOT, "sim")
    simulator = EDASimulator(sim_dir)
    sim_res = simulator.run_flow([rtl_path, tb_path], top_module=tb_module)

    passed = bool(sim_res.get("success") or sim_res.get("passed"))
    sim_log = sim_res.get("log", "")
    sim_stage = sim_res.get("stage", "sim")

    update_job(
        job_id,
        passed=passed,
        sim_log=sim_log,
        lint_report=lint_report,
        verilog_code=_read_text(rtl_path),
    )
    return {
        "passed": passed,
        "sim_log": sim_log[:4000],
        "sim_stage": sim_stage,
    }


def _sync_reflection_repair(
    job_id: str, rtl_path: str, tb_path: str, tb_module: str, sim_stage: str, sim_log: str, retry_count: int
) -> Dict[str, Any]:
    new_retry = int(retry_count) + 1
    update_job(
        job_id,
        current_step="Task_ReflectionRepair",
        step_label=f"Reflection Loop Auto-Repair (Attempt {new_retry}/3)...",
        retry_count=new_retry,
    )
    sim_dir = os.path.join(PROJECT_ROOT, "sim")
    agent = ReflectionAgent(EDASimulator(sim_dir))
    sim_result = {"success": False, "passed": False, "stage": sim_stage, "log": sim_log}
    agent.apply_auto_repair([rtl_path, tb_path], sim_result, top_module=tb_module)

    update_job(
        job_id,
        verilog_code=_read_text(rtl_path),
        testbench_code=_read_text(tb_path),
    )
    return {"retry_count": new_retry}


def _sync_generate_diagrams(
    job_id: str, rtl_path: str, module_name: str, passed: bool, tb_path: str = ""
) -> Dict[str, Any]:
    setup_eda_path()
    update_job(
        job_id,
        current_step="Task_GenerateDiagrams",
        step_label="Generating Logic SVG, Mermaid Block/FSM, Waveform & Quartus BDF...",
    )
    verilog_code = _read_text(rtl_path)
    logic_svg, svg_err = generate_logic_svg(rtl_path, top_module=module_name)
    mermaid_block = generate_mermaid_block(verilog_code, module_name)
    mermaid_fsm = generate_mermaid_fsm(verilog_code)

    sim_dir = os.path.join(PROJECT_ROOT, "sim")
    vcd_path = find_vcd_path(sim_dir, module_name, tb_path=tb_path or None)
    waveform_data = parse_vcd(vcd_path) if vcd_path else {"timescale": "1ns", "end_time": 0, "signals": []}
    vcd_delta = None
    if vcd_path:
        try:
            from vcd_inspector import inspect_vcd_delta
            job_rec = get_job(job_id) or {}
            vcd_delta = inspect_vcd_delta(
                vcd_path,
                sim_log=job_rec.get("sim_log", ""),
                window_steps=6,
            )
        except Exception:
            vcd_delta = None

    bdf_path = ""
    try:
        quartus_dir = get_circuit_quartus_dir(PROJECT_ROOT, module_name)
        project_name = "".join(w.capitalize() for w in module_name.split("_")) or module_name
        vcd_out = os.path.join(sim_dir, f"{module_name}.vcd")
        _, _, bdf_path, _ = setup_quartus_and_bdf(
            quartus_dir, project_name, module_name, rtl_path, [rtl_path], DuongDanVcd=vcd_out
        )
    except Exception:
        bdf_path = ""

    final_status = "completed" if passed else "completed_with_warnings"
    update_job(
        job_id,
        status=final_status,
        current_step="EndEvent_Completed",
        step_label="Completed!" if passed else "Completed (Check Simulation Log)",
        logic_svg=logic_svg,
        logic_svg_error=svg_err,
        mermaid_block=mermaid_block,
        mermaid_fsm=mermaid_fsm,
        waveform_data=waveform_data,
        vcd_delta=vcd_delta,
        vcd_path=vcd_path,
        bdf_path=bdf_path or "",
        verilog_code=verilog_code,
    )
    return {"diagram_ready": True}


def build_worker(grpc_address: str = "localhost:26500") -> ZeebeWorker:
    channel = create_insecure_channel(grpc_address=grpc_address)
    worker = ZeebeWorker(channel)

    @worker.task(task_type="spec-analyzer")
    async def handle_spec_analyzer(job_id: str, prompt: str) -> Dict[str, Any]:
        return await asyncio.to_thread(_sync_analyze_spec, job_id, prompt)

    @worker.task(task_type="verilog-generator")
    async def handle_verilog_generator(
        job_id: str, spec_path: str, module_name: str, category: str, use_distilled: bool = False
    ) -> Dict[str, Any]:
        return await asyncio.to_thread(
            _sync_generate_verilog, job_id, spec_path, module_name, category, use_distilled
        )

    @worker.task(task_type="eda-verifier")
    async def handle_eda_verifier(job_id: str, rtl_path: str, tb_path: str, tb_module: str) -> Dict[str, Any]:
        return await asyncio.to_thread(_sync_verify_eda, job_id, rtl_path, tb_path, tb_module)

    @worker.task(task_type="reflection-repair")
    async def handle_reflection_repair(
        job_id: str,
        rtl_path: str,
        tb_path: str,
        tb_module: str,
        sim_stage: str = "sim",
        sim_log: str = "",
        retry_count: int = 0,
    ) -> Dict[str, Any]:
        return await asyncio.to_thread(
            _sync_reflection_repair, job_id, rtl_path, tb_path, tb_module, sim_stage, sim_log, retry_count
        )

    @worker.task(task_type="diagram-generator")
    async def handle_diagram_generator(
        job_id: str, rtl_path: str, module_name: str, passed: bool = False, tb_path: str = ""
    ) -> Dict[str, Any]:
        return await asyncio.to_thread(_sync_generate_diagrams, job_id, rtl_path, module_name, passed, tb_path)

    return worker


async def main() -> None:
    grpc_addr = os.environ.get("ZEEBE_ADDRESS", "localhost:26500")
    print(f"[Camunda Worker] Connecting to Zeebe at {grpc_addr}...")
    worker = build_worker(grpc_addr)
    await worker.work()


if __name__ == "__main__":
    asyncio.run(main())
