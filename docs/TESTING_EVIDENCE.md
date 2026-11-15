# Testing evidence index

This index separates owner-reported test results from files physically included in the repository. The owner confirmed real Windows 11 tests and their outcomes, but **no screenshot files were supplied**. Accordingly, the checklist below is not evidence that images exist; do not fabricate or create placeholder screenshots.

## Recommended screenshot checklist

Capture screenshots directly from the application, include the complete relevant screen, and avoid exposing unrelated personal information. Copy verified captures into `docs/evidence/` using these filenames:

| Filename | What the screenshot should demonstrate | Current file status |
|---|---|---|
| `01-before-installation.png` | Manage Tools before installation, showing KiCad and Ngspice as Missing | Not supplied |
| `02-install-confirmation.png` | KiCad install confirmation showing the allowlisted package operation before confirming | Not supplied |
| `03-kicad-installed-verified.png` | Rebuilt application showing KiCad 10.0.8, Installed status, and its executable path | Not supplied |
| `04-dependency-checker.png` | Dependency Checker results after the rebuilt-app scan | Not supplied |
| `05-activity-logs.png` | Activity Logs reflecting the actual scan/operation history, including the initial verification failure and later successful detection if the log remains available | Not supplied |

## Evidence statements

- The five filenames above are recommendations only; they do not currently exist in this repository.
- The manually observed outcomes are recorded in [testing.md](testing.md) and [FINAL_VALIDATION_REPORT.md](FINAL_VALIDATION_REPORT.md) as owner-reported results.
- The first automatic KiCad installation completed and was independently confirmed with `winget list`. The initial post-install verification failed. The executable-detection fix was then rebuilt and the owner reports KiCad 10.0.8 verification passed in that rebuilt application. A second fresh installation was not performed.
- Automated test results are separate from manual screenshots and are reported as 58 passing tests in the validation report.
