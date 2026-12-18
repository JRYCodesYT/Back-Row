# Back Row

See how your slides hold up from the front row to the far corner.

Open a PDF or PowerPoint deck, choose a monitor, TV, or projector, and move the seat. Back Row puts the original next to the preview. Click a review note to find the words it refers to.

![Venice from the World Tour deck, compared with the front-on projector preview](docs/projector-preview.png)

## Run it on Windows

The [source-only beta](https://github.com/JRYCodesYT/Back-Row/releases/tag/v0.1.0-beta) is separate from the [private Windows installer prerelease](https://github.com/JRYCodesYT/Back-Row/releases/tag/v0.1.0-beta.doodle.20261218). The installer is unsigned and still under security review. Keep it private.

The beta is for 64-bit Windows. Back Row uses Microsoft [WebView2](https://developer.microsoft.com/en-us/microsoft-edge/webview2/) for the preview and [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html#windows) with the English language data for text recognition. Back Row looks for Tesseract on PATH and in its usual Program Files location.

For PowerPoint or OpenDocument decks, install [LibreOffice](https://www.libreoffice.org/download/). It converts the deck locally without overwriting it. PDFs don't need LibreOffice. Google Slides can be exported as PDF or PowerPoint first.

1. [Build from source](#build), then run `dist\Back-Row\Back-Row.exe`.
2. Drop a deck into the window or click **Open slides**.
3. Use the display and seat controls above the comparison. Try the [World Tour sample deck](examples/world-tour.pdf) first.

## What the outlines mean

![Chongqing from the World Tour deck, previewed from an off-center seat on a TV](docs/side-seat-preview.png)

Photos shown above: [Rialto Bridge by h_laca](https://commons.wikimedia.org/wiki/File:Canal_Grande_%28_Ponte_di_Rialto_%29%2C_Venezia_-_panoramio.jpg), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/); [Liziba Station by Chen Hualin](https://commons.wikimedia.org/wiki/File:A_train_of_Chongqing_Rail_Transit_Line_2_coming_through_a_residential_building_at_Liziba.jpg), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Photos cropped. Full credits are in the deck.

- **Original:** orange marks words the text scan missed in the straight-on display preview.
- **From your seat:** green, amber, and red are estimates based on text size, contrast, and seat position. They aren't OCR grades or a guarantee of what someone can read.
- **Word score:** hover over a highlighted word to see its score out of 10, why it was flagged, and what to change.
- **Review notes:** click one to locate its words on the slide.

![The hand-drawn word-score popup showing a score, reason, and suggested fix](docs/word-score.png)

Back Row checks static slides, up to 40 pages from an input of up to 80 MB.
It can check labels inside images or maps, yet may make errors.
Fonts and layout in PowerPoint decks may shift during conversion; use a PDF export if you need the exact layout.
There is no account or upload.
The app processes decks locally and removes its temporary report on normal close.

## Build

From PowerShell on 64-bit Windows with Python 3.15 and the .NET Framework compiler:

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\scripts\build.ps1
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The build script verifies and uses the pinned WebView2 SDK package. It writes `dist\Back-Row\Back-Row.exe` with its runtime files, plus a portable ZIP. Use `-Installer` to build a per-user setup EXE. The executable is unsigned. Local setup and smoke tests are in [the release notes](docs/release.md).

To generate a standalone report from source without opening the Windows app:

```powershell
.\.venv\Scripts\python.exe back_row.py examples/bicycle-racks.pdf --out sample-report.html
```

The [repo license](LICENSE) applies to Back Row's source. See [third-party notices](THIRD_PARTY_NOTICES.md) for bundled and optional components.
