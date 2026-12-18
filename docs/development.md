# Build Back Row on Windows

Requirements: 64-bit Windows, Python 3.15, and the .NET Framework C# compiler. Install Inno Setup if you want to build the installer. See the [Windows setup notes](GETTING_STARTED.txt) for optional runtime tools.

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\scripts\build.ps1 -Python .\.venv\Scripts\python.exe
```

The build script verifies the pinned WebView2 SDK package and creates a folder build, portable ZIP, and SHA-256 checksum in `dist`. Add `-Installer` to compile the optional Windows installer and its checksum. The build script does not sign the packages. The separately packaged private prerelease should not be assumed to match this source snapshot exactly.

To generate a report without opening the desktop app:

```powershell
.\.venv\Scripts\python.exe back_row.py examples/film-night.pdf --out film-night-report.html
```

- `backrow/scan.py`: text detection and readability checks
- `backrow/office.py`: local presentation conversion
- `backrow/report.py` and `backrow/assets/`: comparison view
- `windows/BackRowWindow.cs`: file picker and Windows preview window

See the [release checklist](release.md) before distributing any Windows build.
