"""Copy notices from the exact dependencies used to build the Windows app."""

import shutil
import sys
from importlib.metadata import distribution
from pathlib import Path


def copy_notices(target):
    for name in ("Pillow", "pypdfium2", "PyInstaller"):
        package = distribution(name)
        for path in package.files or ():
            if not any(part.endswith(".dist-info") for part in path.parts):
                continue
            filename = path.name.lower()
            if "licenses" not in path.parts and not filename.startswith(("license", "notice")):
                continue
            rel = next(i for i, part in enumerate(path.parts) if part.endswith(".dist-info"))
            destination = target / name / Path(*path.parts[rel + 1 :])
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path.locate(), destination)

    python_license = Path(sys.base_prefix) / "LICENSE.txt"
    if not python_license.is_file():
        raise FileNotFoundError("Could not find the installed CPython license.")
    shutil.copyfile(python_license, target / "CPython.txt")


if __name__ == "__main__":
    copy_notices(Path(sys.argv[1]))
