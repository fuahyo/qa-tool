# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['run_qa_tool.py'],  # Changed from qa_tool_streamlit.py to your wrapper
    pathex=[],
    binaries=[],
    datas=[
        ('qa_tool_streamlit.py', '.'),
        ('drb_template.py', '.'),
    ], 
    hiddenimports=[
        'streamlit',
        'streamlit.web',  # Add these
        'streamlit.web.cli',
        'streamlit.runtime',
        'pandas',
        'numpy',
        'sqlite3',
        'altair',
        'pyarrow',
        'protobuf',
        'importlib_metadata',
        'click',  # Streamlit CLI depends on click
    ],
    hookspath=['.'],  
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='QA_Tool',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # This is equivalent to --windowed
    disable_windowed_traceback=False,
    argv_emulation=True,  # Important for macOS
    target_arch=None,
    codesign_identity=None,  # Set this if you want to codesign
    entitlements_file=None,  # Add path to entitlements file if needed
    icon=['icon.icns']  # macOS icon file
)

def get_streamlit_metadata():
    import streamlit
    from pathlib import Path
    streamlit_path = Path(streamlit.__file__).parent
    dist_info = list(streamlit_path.glob('../streamlit-*.dist-info'))
    return [(str(d), 'streamlit') for d in dist_info]

a.datas += get_streamlit_metadata()