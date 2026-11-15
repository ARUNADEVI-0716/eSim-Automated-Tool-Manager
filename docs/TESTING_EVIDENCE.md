# Testing evidence index

The five PNG screenshots and one MP4 listed below are present in `docs/evidence/`. Each PNG was opened and visually inspected. The demonstration video file exists, but its playback/content was not reviewed in this environment. Owner-reported manual test results are identified separately from automated test results.

## Screenshot inventory

| Exact filename | Visible content | Evidence scope |
|---|---|---|
| [`01-before-installation.png`](evidence/01-before-installation.png) | Manage Tools shows KiCad and Ngspice as Missing, with no executable paths found. | Visual evidence of the missing-tool scan. |
| [`02-post-install-dashboard.png`](evidence/02-post-install-dashboard.png) | Dashboard shows KiCad Installed and verified at 10.0.8 and Ngspice Missing. | Shows the post-install dashboard state. The image does not show the confirmation dialog; that dialog was separately reported by the owner as manually observed. |
| [`03-kicad-installed-verified.png`](evidence/03-kicad-installed-verified.png) | Manage Tools shows KiCad Installed and verified at 10.0.8, with a per-user executable path; Ngspice is Missing. | Visual evidence of the detected KiCad version/path and missing Ngspice. |
| [`04-dependency-checker.png`](evidence/04-dependency-checker.png) | Dependency Checker shows KiCad Installed and verified at 10.0.8 and Ngspice Missing, with recommendations. The executable path is clipped in the table. | Visual evidence of the dependency scan. The visible Windows account name is acceptable for this private internship submission. |
| [`05-activity-logs.png`](evidence/05-activity-logs.png) | Activity Logs show successful KiCad verification and scans, along with earlier scans where both tools were Missing. | Supports later successful detection and earlier missing states. The visible portion does not show an installation event or initial post-install failure entry. |

The installation confirmation is owner-reported, not demonstrated by a screenshot. The renamed Dashboard screenshot is evidence of the post-install state only.

## Video

- [`esim-tool-manager-demo.mp4`](evidence/esim-tool-manager-demo.mp4) — file exists in `docs/evidence/` (49,335,838 bytes). Playback was not reviewed, so this index does not claim what the video demonstrates.

## Manual Windows 11 results reported by the project owner

- Missing KiCad and missing Ngspice detection passed.
- winget v1.29.380 found the exact package `KiCad.KiCad`; the application's installation confirmation dialog was observed and accepted.
- The first application-driven KiCad installation completed and was independently confirmed with `winget list --id KiCad.KiCad --exact` as KiCad 10.0.8.
- The initial post-install scan failed because the detector did not find the per-user KiCad path or recognize `kicad.exe`. That defect was fixed and the application rebuilt.
- The owner reports that the rebuilt application detected KiCad 10.0.8 and its executable path, and that Dependency Checker and Activity Logs were manually verified.
- **No second fresh installation was performed with the rebuilt application.**

These manual results are owner-reported and distinct from automated tests. Windows Ngspice automatic installation is unsupported, and real Linux package installation remains unverified.

## Automated results

Python compilation passed and 58 automated tests passed. The suite includes mocked package-manager workflows and temporary KiCad install-layout fixtures; it did not perform the real KiCad installation reported above. See [FINAL_VALIDATION_REPORT.md](FINAL_VALIDATION_REPORT.md) and [testing.md](testing.md).
