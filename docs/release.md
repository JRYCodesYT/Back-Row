# First release

Suggested GitHub name: `Back-Row`

**About:** Preview PDF and PowerPoint slides from different seats on a projector, TV, or monitor. Spot hard-to-read text, click to find it, and get tips on font size, weight, and contrast. Runs locally on Windows.

Suggested topics: `presentations`, `powerpoint`, `ocr`, `windows`, `pdf`.

Tag: `v0.1.0-beta`

## Release notes

Open a slide deck and compare it with a projector, TV, or monitor preview. Adjust the seat, check the readability outlines, and click a review note to find the affected line. Scanning runs locally.

This is the first Windows beta. The preview is an estimate. Files with animations are checked as static slides.

## Before publishing

- Run the unit tests and try the example PDF in the actual Windows app.
- On a second or clean Windows PC, try a PDF with Tesseract installed, a PowerPoint deck with LibreOffice installed, and the no-Tesseract error. Don't call the download self-contained: it needs these programs and WebView2.
- Attach the release ZIP from `dist/` to GitHub Releases. Keep the EXE, build caches, and temporary HTML out of Git.
- Use the included fictional sample and screenshot. Reports contain images and text from the source slides; don't publish a report from a private deck.

## Where things live

`backrow/scan.py` extracts text and checks it against each display. `backrow/office.py` handles local presentation conversion. `backrow/report.py` and `backrow/assets/` build the preview. The Windows file picker, drop target, and WebView live in `windows/BackRowWindow.cs`.
