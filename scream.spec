# PyInstaller spec: `poetry run pyinstaller --noconfirm scream.spec`
from PyInstaller.utils.hooks import collect_data_files

from scream import __version__

hidden = [
    "pynput.keyboard._darwin", "pynput.mouse._darwin", "pynput._util.darwin",
    "Quartz", "AppKit", "Foundation", "ServiceManagement", "ApplicationServices", "objc",
]
a = Analysis(
    ["scream/__main__.py"],
    pathex=["."],
    datas=collect_data_files("sounddevice") + collect_data_files("_sounddevice_data") + [("assets/menu", "assets/menu")],
    hiddenimports=hidden,
    excludes=["tkinter", "pytest"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Scream", console=False, argv_emulation=False)
coll = COLLECT(exe, a.binaries, a.datas, name="Scream")
app = BUNDLE(
    coll,
    name="Scream.app",
    icon="assets/Scream.icns",
    bundle_identifier="com.scream.dictation",
    version=__version__,
    info_plist={
        "CFBundleName": "Scream",
        "CFBundleDisplayName": "Scream",
        "CFBundleShortVersionString": __version__,
        "CFBundleVersion": __version__,
        "LSUIElement": True,  # menu-bar app, no Dock icon
        "LSMinimumSystemVersion": "13.0",
        "NSMicrophoneUsageDescription": "Scream records your voice while you hold the talk key, to turn it into text.",
        "NSAppleEventsUsageDescription": "Scream pastes text into the app you are using.",
    },
)
