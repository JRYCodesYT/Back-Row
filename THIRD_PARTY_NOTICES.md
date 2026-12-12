# Third-party notices

Back Row's source license does not replace the licenses of the components below.

| Component | Use |
| --- | --- |
| [CPython](https://www.python.org/download/releases/3.0/license/) and [PyInstaller](https://pyinstaller.org/en/stable/license.html) | Python runtime and Windows packaging. PyInstaller's bootloader has a distribution exception. |
| [Pillow](https://pillow.readthedocs.io/en/stable/about.html#license) | Slide image processing. |
| [pypdfium2 and PDFium](https://pypdfium2.readthedocs.io/en/stable/readme.html#licensing) | PDF rendering and text extraction. The wheel includes licensing files for PDFium and its dependencies. |
| [Microsoft WebView2 SDK](https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.2903.40) | Windows preview control and loader. The WebView2 Runtime is installed separately. |
| [Tesseract](https://github.com/tesseract-ocr/tesseract) | Local OCR; installed separately. |
| [LibreOffice](https://www.libreoffice.org/about-us/licenses/) | Optional local deck conversion; installed separately. |

The build script puts license and notice files for the bundled dependencies in the release ZIP. The sample deck and screenshot were made for Back Row.
