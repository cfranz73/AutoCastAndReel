# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for the two AutoCastAndReel single-file executables: `AutoCastAndReel`
(console) and `AutoCastAndReel-gui` (windowed, opens the GUI).

Build with: uv run pyinstaller --clean --noconfirm packaging/AutoCastAndReel.spec
"""

from PyInstaller.utils.hooks import collect_data_files, copy_metadata

datas, binaries, hiddenimports = [], [], []
# importlib.metadata.version("autocastandreel") needs the dist-info inside the bundle.
datas += copy_metadata("autocastandreel")
datas += collect_data_files("soundcard")  # it reads bundled *.py.h headers at import
datas += collect_data_files("ttkbootstrap")  # themes and icons
datas += [("../src/autocastandreel/assets", "autocastandreel/assets")]
# Pillow's C extension _imagingtk imports this at load time (ttkbootstrap uses PIL.ImageTk);
# PyInstaller can't see imports made from C.
hiddenimports += ["PIL._tkinter_finder"]
EXCLUDES = ["matplotlib", "torch", "torchvision"]

a = Analysis(
    ["../src/autocastandreel/__main__.py"],
    pathex=["../src"],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=EXCLUDES,
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="AutoCastAndReel",
    debug=False,
    strip=False,
    upx=False,
    console=True,
    icon="app_icon.ico",  # what Explorer and the taskbar show for the .exe
)

g = Analysis(
    ["gui_entry.py"],
    pathex=["../src"],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=EXCLUDES,
    noarchive=False,
)
gui_pyz = PYZ(g.pure)
gui_exe = EXE(
    gui_pyz,
    g.scripts,
    g.binaries,
    g.datas,
    [],
    name="AutoCastAndReel-gui",
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon="app_icon.ico",
)
