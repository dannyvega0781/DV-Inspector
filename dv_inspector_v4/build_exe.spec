# build_exe.spec — DV Inspector v4
# Run: pyinstaller build_exe.spec
import sys
from PyInstaller.utils.hooks import collect_submodules

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=[],
    hiddenimports=[
        'PIL._tkinter_finder',
        'tkinter', 'tkinter.ttk', 'tkinter.filedialog',
        'reportlab', 'reportlab.pdfgen', 'reportlab.lib',
        'numpy', 'fitz', 'pypdf',
        'docx', 'openpyxl', 'pptx',
        'bs4', 'lxml', 'chardet', 'piexif',
        'email', 'email.policy',
    ] + collect_submodules('analyzers')
      + collect_submodules('core')
      + collect_submodules('ui')
      + collect_submodules('reports')
      + collect_submodules('utils'),
    hookspath=[],
    runtime_hooks=[],
    excludes=['matplotlib','scipy','pandas','pytest'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz, a.scripts, a.binaries, a.zipfiles, a.datas,
    name='DVInspector_v4',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    onefile=True,
    icon=None,
)
