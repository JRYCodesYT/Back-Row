# Security

Back Row processes slide decks locally. It does not require an account or send a deck to a Back Row server. WebView2, Tesseract, and LibreOffice have their own installation and update behavior.

An earlier Windows package was withdrawn after a sandbox flagged possible access to mail credentials in the Windows registry. The alert did not establish that credentials were obtained. It has not been traced to a specific component. Do not use or redistribute that earlier package.

The public Windows beta is unsigned. ClamAV 1.5.5 (daily definitions 28215, December 18, 2026) reported no detections in the exact published installer and the packaged app files during a local scan. This does not resolve the older sandbox alert or guarantee safety. The final installer was not executed as part of that scan. Use the release SHA-256 to verify your download. Do not run it if your antivirus reports malware.

Use GitHub's private vulnerability reporting if it is enabled. Include the version, file hash, and what you observed. Do not include credentials, private slides, or registry exports in a public issue.
