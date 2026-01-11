# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas = [
    ('d:\\python\\ScreenRecording_V2\\.venv\\Lib\\site-packages\\imageio-2.37.2.dist-info', 'imageio-2.37.2.dist-info'),
    ('d:\\python\\ScreenRecording_V2\\.venv\\Lib\\site-packages\\moviepy-2.2.1.dist-info', 'moviepy-2.2.1.dist-info'),
]
binaries = [('ffmpeg.exe', '.')]
hiddenimports = ['pyaudiowpatch', 'PIL', 'PIL._tkinter_finder']
tmp_ret = collect_all('pyaudiowpatch')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ScreenRecorderPro',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='ScreenRecorderPro',
)
