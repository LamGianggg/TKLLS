# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['camunda_web/desktop_app.py'],
    pathex=['.', 'camunda_web', 'agent'],
    binaries=[],
    datas=[('camunda_web/static', 'camunda_web/static'), ('camunda_web/spec2rtl_process.bpmn', 'camunda_web'), ('camunda_web/docker-compose.yml', 'camunda_web'), ('agent', 'agent')],
    hiddenimports=['camunda_web.app', 'camunda_web.worker', 'camunda_web.diagram_gen', 'camunda_web.eda_env', 'camunda_web.job_store', 'camunda_web.vcd_parser', 'uvicorn.logging', 'uvicorn.loops.auto', 'uvicorn.protocols.http.auto', 'uvicorn.lifespan.on'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['PySide6', 'PyQt5', 'PyQt6', 'PySide2'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Spec2RTL',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
