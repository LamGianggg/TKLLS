"""Desktop application launcher for Spec2RTL x Camunda 8 (pywebview + uvicorn + c8run)."""

import os
import socket
import subprocess
import sys
import threading
import time
import urllib.request

import uvicorn
import webview

if getattr(sys, "frozen", False):
    BUNDLE_DIR = sys._MEIPASS
    APP_ROOT = os.path.dirname(os.path.abspath(sys.executable))
else:
    BUNDLE_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    APP_ROOT = BUNDLE_DIR

CAMUNDA_WEB_DIR = os.path.join(BUNDLE_DIR, "camunda_web")
AGENT_DIR = os.path.join(BUNDLE_DIR, "agent")
for p in (BUNDLE_DIR, CAMUNDA_WEB_DIR, AGENT_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from camunda_web.app import app as fastapi_app  # noqa: E402


def _is_port_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=1.0):
            return True
    except OSError:
        return False


def _find_c8run_start() -> str:
    candidates = [
        os.path.join(APP_ROOT, "c8run", "c8run.exe"),
        os.path.join(APP_ROOT, "c8run", "start.bat"),
        r"C:\c8run\c8run.exe",
        r"C:\c8run\start.bat",
        r"D:\c8run\c8run.exe",
        r"D:\c8run\start.bat",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return ""


def _start_camunda_if_needed() -> subprocess.Popen | None:
    if _is_port_open("127.0.0.1", 26500):
        return None

    c8run_bin = _find_c8run_start()
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    if c8run_bin:
        cmd = [c8run_bin, "start"] if c8run_bin.endswith(".exe") else [c8run_bin]
        return subprocess.Popen(
            cmd,
            cwd=os.path.dirname(c8run_bin),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creationflags,
        )

    compose_file = os.path.join(APP_ROOT, "camunda_web", "docker-compose.yml")
    if not os.path.exists(compose_file):
        compose_file = os.path.join(CAMUNDA_WEB_DIR, "docker-compose.yml")
    if os.path.exists(compose_file):
        try:
            subprocess.Popen(
                ["docker", "compose", "-f", compose_file, "up", "-d"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=creationflags,
            )
        except Exception:
            pass
    return None


def _run_uvicorn(port: int) -> None:
    config = uvicorn.Config(fastapi_app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    server.run()


def _wait_for_server(url: str, timeout_s: float = 20.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.0) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.3)


def main() -> None:
    port = 8000
    c8_proc = _start_camunda_if_needed()

    server_thread = threading.Thread(target=_run_uvicorn, args=(port,), daemon=True)
    server_thread.start()
    _wait_for_server(f"http://127.0.0.1:{port}/api/health", timeout_s=20.0)

    webview.create_window(
        "Spec2RTL x Camunda 8",
        f"http://127.0.0.1:{port}",
        width=1360,
        height=860,
        min_size=(960, 640),
    )
    webview.start()

    if c8_proc and c8_proc.poll() is None:
        try:
            c8_proc.terminate()
        except Exception:
            pass


if __name__ == "__main__":
    main()
