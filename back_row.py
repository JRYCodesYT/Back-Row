"""Compare a slide deck with a simulated seat view."""

import argparse
import math
import os
import subprocess
import sys
import tempfile
import time
import webbrowser
from pathlib import Path

from backrow.office import DECK_EXTENSIONS, convert_deck
from backrow.scan import check
from backrow.settings import PRESETS


def desktop():
    if os.name != "nt":
        print(
            "The desktop app runs on Windows. Pass a PDF and --out to use the CLI.", file=sys.stderr
        )
        return 2
    if getattr(sys, "frozen", False):
        host = Path(sys._MEIPASS) / "BackRowWindow.exe"
    else:
        host = Path(__file__).resolve().parent / ".build" / "host" / "BackRowWindow.exe"
    args = [str(host), sys.executable]
    if not getattr(sys, "frozen", False):
        args += ["--source", str(Path(__file__).resolve())]
    try:
        return subprocess.run(args).returncode
    except OSError:
        import ctypes

        ctypes.windll.user32.MessageBoxW(
            None, "Back Row could not open its window. Try reinstalling the app.", "Back Row", 0x10
        )
        return 2


def estimate_progress(i, n, elapsed):
    prefix = f"Checking slide {i} of {n}"
    if i <= 1:
        return prefix + "  |  Estimating time..."
    guess = max(1, elapsed / (i - 1) * (n - i + 1))
    if guess < 5:
        return prefix + "  |  Under 5 sec left"
    sec = 5 * math.ceil(guess / 5)
    mins, seconds = divmod(sec, 60)
    duration = (
        (f"{mins} min {seconds} sec" if seconds else f"{mins} min") if mins else f"{seconds} sec"
    )
    return prefix + f"  |  About {duration} left"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        return desktop()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("deck", type=Path, help="PDF or slide deck to check")
    p.add_argument("--out", type=Path, default=Path("back-row-report.html"))
    p.add_argument("--preset", choices=sorted(PRESETS), default="back")
    p.add_argument("--open", action="store_true")
    p.add_argument("--status-file", type=Path, help=argparse.SUPPRESS)
    args = p.parse_args(argv)

    def notify(message):
        if args.status_file:
            try:
                args.status_file.write_text(message, encoding="utf-8")
            except OSError:
                pass

    scan_start = None

    def progress(i, n):
        nonlocal scan_start
        stamp = time.monotonic()
        if scan_start is None:
            scan_start = stamp
        notify(estimate_progress(i, n, stamp - scan_start))
        if sys.stderr:
            print(f"Slide {i}/{n}", file=sys.stderr)

    try:
        if args.deck.suffix.lower() in DECK_EXTENSIONS:
            notify("Preparing slides...")
            with tempfile.TemporaryDirectory(prefix="BackRow-Convert-") as folder:
                pdf = convert_deck(args.deck, Path(folder))
                result, slides = check(
                    pdf, args.preset, args.out, progress, display_name=args.deck.name
                )
        else:
            result, slides = check(args.deck, args.preset, args.out, progress)
    except (ValueError, OSError, ImportError) as error:
        notify("Error: " + str(error))
        if sys.stderr:
            print(f"Back Row: {error}", file=sys.stderr)
        return 2
    print(
        f"{sum(bool(slide.get('flagged')) for slide in slides)} of {len(slides)} slides flagged. {result}"
    )
    if args.open:
        webbrowser.open(result.as_uri())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
