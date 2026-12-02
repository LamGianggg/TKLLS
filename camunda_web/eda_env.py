"""Helper to configure PATH for OSS CAD Suite (yosys, iverilog) and npm global tools (netlistsvg)."""

import os
import shutil


DEFAULT_OSS_CAD_ROOTS = [
    r"D:\Downloads\oss-cad-suite-windows-x64-20261201\oss-cad-suite",
    r"C:\oss-cad-suite",
    r"D:\oss-cad-suite",
]


def setup_eda_path() -> dict:
    """Ensure OSS CAD Suite and npm global bins are on PATH. Returns discovered tool paths."""
    extra_dirs = []
    for root in DEFAULT_OSS_CAD_ROOTS:
        bin_dir = os.path.join(root, "bin")
        lib_dir = os.path.join(root, "lib")
        if os.path.isdir(bin_dir):
            extra_dirs.append(bin_dir)
        if os.path.isdir(lib_dir):
            extra_dirs.append(lib_dir)

    appdata = os.environ.get("APPDATA", "")
    if appdata:
        npm_bin = os.path.join(appdata, "npm")
        if os.path.isdir(npm_bin):
            extra_dirs.append(npm_bin)

    current_path = os.environ.get("PATH", "")
    path_parts = current_path.split(os.pathsep) if current_path else []
    for d in reversed(extra_dirs):
        if d not in path_parts:
            path_parts.insert(0, d)
    os.environ["PATH"] = os.pathsep.join(path_parts)

    return {
        "yosys": shutil.which("yosys"),
        "iverilog": shutil.which("iverilog"),
        "vvp": shutil.which("vvp"),
        "netlistsvg": shutil.which("netlistsvg"),
    }
