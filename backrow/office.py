"""Convert presentation files with a local LibreOffice installation."""

import os
import shutil
import subprocess
from pathlib import Path

DECK_EXTENSIONS = {
    ".ppt",
    ".pptx",
    ".pptm",
    ".pps",
    ".ppsx",
    ".ppsm",
    ".pot",
    ".potx",
    ".potm",
    ".odp",
}


def deck_converter():
    candidates = []
    if os.name == "nt":
        local = os.environ.get("LOCALAPPDATA")
        if local:
            candidates.append(Path(local) / "Back Row" / "Converter" / "program" / "soffice.com")
            candidates.extend(
                sorted(
                    (Path(local) / "Back Row" / "Converter").glob(
                        "LibreOffice*/program/soffice.com"
                    )
                )
            )
        for root in ("ProgramFiles", "ProgramFiles(x86)"):
            if root in os.environ:
                candidates.append(
                    Path(os.environ[root]) / "LibreOffice" / "program" / "soffice.com"
                )
    found = shutil.which("soffice.com" if os.name == "nt" else "soffice")
    if found:
        candidates.append(Path(found))
    return next(
        (
            p
            for p in candidates
            if p.is_file() and (os.name != "nt" or (p.parent / "cppuhelper3MSC.dll").is_file())
        ),
        None,
    )


def convert_deck(path, folder):
    path = Path(path).expanduser().resolve()
    if not path.is_file() or path.suffix.lower() not in DECK_EXTENSIONS:
        raise ValueError("Choose a PowerPoint, OpenDocument presentation, or PDF.")
    if path.stat().st_size > 80 * 1024 * 1024:
        raise ValueError("This presentation is over 80 MB. Try a smaller copy.")
    converter = deck_converter()
    if converter is None:
        raise ValueError(
            "Opening PowerPoint files needs the local LibreOffice converter. PDFs still open directly."
        )
    profile = Path(folder) / "profile"
    user = profile / "user"
    user.mkdir(parents=True)
    (user / "registrymodifications.xcu").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<oor:items xmlns:oor="http://openoffice.org/2001/registry">'
        '<item oor:path="/org.openoffice.Office.Common/Security/Scripting"><prop oor:name="MacroSecurityLevel" oor:op="fuse"><value>3</value></prop></item>'
        '<item oor:path="/org.openoffice.Office.Impress/Misc"><prop oor:name="UpdateLinksOnLoad" oor:op="fuse"><value>0</value></prop></item>'
        "</oor:items>",
        encoding="utf-8",
    )
    args = [
        str(converter),
        "-env:UserInstallation=" + profile.as_uri(),
        "--headless",
        "--nologo",
        "--nodefault",
        "--norestore",
        "--convert-to",
        "pdf:impress_pdf_Export",
        "--outdir",
        str(folder),
        str(path),
    ]
    set_error_mode = None
    if os.name == "nt":
        import ctypes

        set_error_mode = ctypes.windll.kernel32.SetErrorMode
        previous_mode = set_error_mode(
            0x8003
        )  # Report missing converter libraries inside Back Row, not in a system popup.
    try:
        p = subprocess.run(
            args,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=90,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.TimeoutExpired:
        raise ValueError("Converting this deck took too long. Try a PDF export.") from None
    finally:
        if set_error_mode is not None:
            set_error_mode(previous_mode)
    rendered = Path(folder) / (path.stem + ".pdf")
    if p.returncode or not rendered.is_file() or not rendered.stat().st_size:
        raise ValueError(
            "Could not open this presentation. If it is locked, export an unlocked PDF."
        )
    return rendered
