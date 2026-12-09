from pathlib import Path

from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo,
)

root = Path(SPECPATH).resolve().parent
icon = root / "assets" / "piko.ico"
version = (root / "VERSION").read_text(encoding="utf-8").strip()
pe_version = (*map(int, version.split(".")), 0)


def version_info(filename):
    return VSVersionInfo(
        ffi=FixedFileInfo(
            filevers=pe_version, prodvers=pe_version, mask=0x3F, flags=0,
            OS=0x40004, fileType=1, subtype=0, date=(0, 0),
        ),
        kids=[
            StringFileInfo([StringTable("040904B0", [
                StringStruct("FileDescription", "Piko — Desktop Companion"),
                StringStruct("ProductName", "Piko — Desktop Companion"),
                StringStruct("OriginalFilename", filename),
                StringStruct("FileVersion", version),
                StringStruct("ProductVersion", version),
            ])]),
            VarFileInfo([VarStruct("Translation", [0x0409, 1200])]),
        ],
    )


analysis = Analysis(
    [str(root / "main.py")],
    pathex=[str(root)],
    datas=[(str(root / "locales" / "tr.json"), "locales"), (str(icon), "assets")],
)
modules = PYZ(analysis.pure)
portable = EXE(
    modules, analysis.scripts, analysis.binaries, analysis.datas,
    name="Piko-Portable", icon=str(icon), version=version_info("Piko-Portable.exe"),
    console=False, uac_admin=False, upx=False,
)
installed = EXE(
    modules, analysis.scripts, [],
    exclude_binaries=True, name="Piko", icon=str(icon), version=version_info("Piko.exe"),
    console=False, uac_admin=False, upx=False,
)
bundle = COLLECT(installed, analysis.binaries, analysis.datas, name="Piko", upx=False)
