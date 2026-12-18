# Security

Back Row processes slide decks locally. It does not require an account or send a deck to a Back Row server. WebView2, Tesseract, and LibreOffice have their own installation and update behavior.

An earlier Windows package was withdrawn after a sandbox flagged possible access to mail credentials in the Windows registry. The alert did not establish that credentials were obtained. It has not been traced to a specific component. Do not use or redistribute that earlier package.

The newer unsigned installer is available only for private review. Its SHA-256 confirms which file was downloaded; it is not a malware verdict. One successful Windows test does not establish a clean scan or compatibility on another setup. Do not publish the installer before reviewing the exact final build.

Use GitHub's private vulnerability reporting if it is enabled. Include the version, file hash, and what you observed. Do not include credentials, private slides, or registry exports in a public issue.
