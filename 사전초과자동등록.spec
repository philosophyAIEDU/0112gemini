# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec file for 사전 초과 자동 등록 프로그램

a = Analysis(
    ['overtime_macro.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=['pynput', 'pynput.mouse', 'pynput.keyboard'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='사전초과자동등록',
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
