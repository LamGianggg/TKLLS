"""Portable cross-platform EDA tool discovery (Icarus Verilog, Yosys, netlistsvg, Quartus II)."""

import os
import shutil
import sys
from typing import Dict, List


_CAMUNDA_WEB_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.abspath(os.path.join(_CAMUNDA_WEB_DIR, ".."))
_AGENT_DIR = os.path.join(_PROJECT_ROOT, "agent")


def _expand_suite_dirs(root: str) -> List[str]:
    if not root:
        return []
    root = os.path.expanduser(root)
    return [
        root,
        os.path.join(root, "bin"),
        os.path.join(root, "lib"),
        os.path.join(root, "mingw64", "bin"),
    ]


def setup_eda_path() -> Dict[str, str]:
    """Ensure portable and system EDA binaries (Windows & Linux) are on PATH.

    Returns discovered executable paths (or empty/None values if not installed).
    """
    candidates: List[str] = []

    # 1. Explicit environment overrides
    for env_key in ("OSS_CAD_SUITE", "EDA_TOOLS_DIR", "IVERILOG_HOME"):
        val = os.environ.get(env_key, "").strip()
        if val:
            candidates.extend(_expand_suite_dirs(val))

    # 2. Repo-relative portable EDA directories
    candidates.extend([
        os.path.join(_PROJECT_ROOT, "..", ".eda-tools", "mingw64", "bin"),
        os.path.join(_PROJECT_ROOT, "..", ".eda-tools", "bin"),
        os.path.join(_PROJECT_ROOT, ".eda-tools", "mingw64", "bin"),
        os.path.join(_PROJECT_ROOT, ".eda-tools", "bin"),
    ])

    # 3. Active Python / Conda / Mamba environments (incl. GPU Lab rtl14b)
    py_dir = os.path.dirname(os.path.abspath(sys.executable)) if sys.executable else ""
    if py_dir:
        candidates.append(py_dir)
    conda_prefix = os.environ.get("CONDA_PREFIX", "").strip()
    if conda_prefix:
        candidates.append(os.path.join(conda_prefix, "bin"))
        candidates.append(os.path.join(conda_prefix, "Library", "bin"))
    candidates.append(os.path.expanduser("~/vlgdb/.mamba/envs/rtl14b/bin"))

    # 4. Standard OSS CAD Suite / Icarus / npm installs (Windows & Linux)
    for root in (
        r"D:\Downloads\oss-cad-suite-windows-x64-20261201\oss-cad-suite",
        r"C:\oss-cad-suite",
        r"D:\oss-cad-suite",
        os.path.expanduser("~/oss-cad-suite"),
        "/opt/oss-cad-suite",
    ):
        candidates.extend(_expand_suite_dirs(root))

    candidates.extend([
        r"C:\iverilog\bin",
        r"D:\iverilog\bin",
        os.path.expanduser("~/.npm-global/bin"),
    ])
    appdata = os.environ.get("APPDATA", "").strip()
    if appdata:
        candidates.append(os.path.join(appdata, "npm"))

    existing_dirs: List[str] = []
    seen = set()
    for d in candidates:
        norm = os.path.normpath(d)
        if norm not in seen and os.path.isdir(norm):
            seen.add(norm)
            existing_dirs.append(norm)

    current_path = os.environ.get("PATH", "")
    path_parts = current_path.split(os.pathsep) if current_path else []
    for d in reversed(existing_dirs):
        if d not in path_parts:
            path_parts.insert(0, d)
    os.environ["PATH"] = os.pathsep.join(path_parts)

    quartus_bin = None
    try:
        if _AGENT_DIR not in sys.path:
            sys.path.insert(0, _AGENT_DIR)
        from eda_finder import find_quartus_map

        quartus_bin = find_quartus_map()
    except Exception:
        quartus_bin = shutil.which("quartus_map")

    return {
        "yosys": shutil.which("yosys"),
        "iverilog": shutil.which("iverilog"),
        "vvp": shutil.which("vvp"),
        "netlistsvg": shutil.which("netlistsvg"),
        "quartus": quartus_bin,
    }
