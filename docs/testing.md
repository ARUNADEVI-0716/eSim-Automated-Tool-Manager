# Testing and verification

## Automated tests

From an activated development environment:

```powershell
python -m compileall -q app tests
python -m pytest -q --basetemp=.pytest-local-temp -p no:cacheprovider
```

The current recorded run used Python 3.14.10: compilation passed and all 58 tests passed. Tests cover service behavior, configuration, PATH validation and mocked rollback, winget/apt adapter responses, safe subprocess invocation, reports, activity logs, seven-screen offscreen navigation, themes, background-work states, Windows KiCad install-folder discovery, version retrieval, and post-operation rescanning.

The automated suite does not modify software installations. Package-manager commands and user-registry operations are mocked; KiCad folder layouts are temporary test fixtures. These tests are not evidence of a fresh real installation.

## Owner-reported Windows 11 integration results

The following real-world results were reported by the project owner, not reproduced by the test runner:

- winget v1.29.380 found the exact allowlisted `KiCad.KiCad` package.
- The application's installation confirmation appeared; the owner confirmed the first KiCad installation. `winget list --id KiCad.KiCad --exact` independently confirmed installed KiCad 10.0.8.
- That first installation's post-install scan failed because the detector did not search the per-user `%LOCALAPPDATA%\Programs\KiCad\<version>\bin` location or recognize `kicad.exe`.
- The detector was fixed and rebuilt. The owner reports that the rebuilt application's KiCad 10.0.8 executable/version verification, Dependency Checker, and Activity Logs passed.
- Missing-KiCad and missing-Ngspice detection passed before installation.
- **No second fresh KiCad installation was performed using the rebuilt application.**

The owner reported this executable location: `%LOCALAPPDATA%\Programs\KiCad\10.0\bin\kicad.exe`.

## Manual evidence files

Five screenshots and a demonstration video are present in `docs/evidence/`; their exact filenames and observed contents are recorded in [TESTING_EVIDENCE.md](TESTING_EVIDENCE.md). `02-post-install-dashboard.png` shows the post-install Dashboard, not the confirmation dialog; the confirmation result is separately owner-reported and was not captured in the screenshot set. `03-kicad-installed-verified.png` shows KiCad Installed and verified at 10.0.8, with Ngspice Missing. The Dependency Checker image shows the same KiCad status/version; its visible Windows account name is acceptable for this private internship submission. The MP4 exists but was not reviewed for playback/content in this environment.

## Further checks that remain useful

- On a separate clean Windows account, test standard-user launch, theme/settings persistence, and PATH add/undo in a disposable profile.
- Test a system-wide KiCad installation, a custom configured path, invalid configured paths, and multiple installed version directories if available.
- Exercise live winget source failure/offline output without confirming a package operation.
- Verify Ubuntu desktop behavior, apt permission messaging, and real installed-tool version output.
- Review physical display scaling, keyboard navigation, and accessibility contrast on target systems.
- Windows Ngspice automatic installation is unsupported; its detection can be checked after a manual installation.
