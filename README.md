# eSim Automated Tool Manager

A standalone PySide6 desktop utility for checking and managing eSim's external EDA dependencies, prepared for **FOSSEE Winter Internship 2026 – eSim Screening Task 5 (Automated Tool Manager, CSE)**. The initial registry includes KiCad and Ngspice. It does not modify eSim source code and does not claim tool compatibility without verified requirements.

## Problem and objective

Setting up the EDA tools required alongside eSim can involve manual executable discovery, version checks, and troubleshooting. This project provides a single desktop interface for those checks and offers carefully constrained package operations where a trusted package manager integration exists. The objectives are reliable detection, clear diagnostics, safe user confirmation, and reproducible reports without making unsupported eSim compatibility claims.

## Features

- Seven desktop screens: Dashboard, Manage Tools, Dependency Checker, Update Manager, Settings, Activity Logs, and About.
- Dark theme by default, optional persistent light theme, keyboard-operable navigation, status cards, and readable tables.
- Original circuit-inspired application icon at 16, 32, 48, and 256 pixels, used by the Qt window/taskbar and Windows executable; SVG source and PNG/ICO assets are in `assets/`.
- Read-only PATH inspection with missing/duplicate entry indicators.
- Validated application-scoped PATH entries on Windows and Linux. On Windows, an optional current-user PATH edit requires explicit confirmation and has an undo action. System-wide PATH is never changed.
- KiCad and Ngspice executable detection, version retrieval, diagnostic recommendations, and individual or combined scans.
- JSON and Markdown dependency report exports; searchable, exportable activity history and persistent update-operation history.
- Indeterminate progress feedback and single-operation locking while background work is active. Package-manager work is not interrupted mid-operation.
- Context-sensitive tool actions with an explicit selected-tool label, package-manager checks, and official download links that open only when clicked.
- Completed full and per-tool scans, settings changes, download-page requests, and operation errors appear in Recent Activity with readable local timestamps.
- Confirmed package operations through allowlisted package IDs and safe subprocess argument arrays (`shell=False`), followed by verification.
- Windows winget and Linux apt adapters. Windows package checks resolve and launch the discovered winget executable, then query the exact allowlisted ID from source `winget`. Since winget CLI does not document structured `show` output, the app requires an explicit package identity in its output and classifies stable HRESULT failures separately; unknown results block installation. Linux apt permission failures are explained; the app never elevates.
- Update discovery only where the local source can be compared reliably. Ubuntu uses the local apt candidate and `dpkg` version ordering, and warns that package lists may be stale. Windows winget update versions remain explicitly unavailable because the app does not parse localized output as a reliable version API.

## Supported platforms and tools

Windows 11 and Linux (Ubuntu/apt intended). Other operating systems can use executable detection where the tools are on `PATH`, but package operations are unsupported. KiCad is configured for winget on Windows and apt on Linux. Windows Ngspice installation remains manual: the official project publishes Windows binaries as compressed archives, but this project does not yet implement a versioned, checksum-verified archive installation workflow. See the [official Ngspice download page](https://ngspice.sourceforge.io/download.html).

Compatibility ranges remain unknown because verified eSim requirements have not been supplied. **The application does not assert eSim compatibility for any KiCad or Ngspice version.**

## Confirmed Windows testing evidence

The following results were reported from real Windows 11 testing by the project owner. The initial automatic KiCad installation completed and was independently confirmed with `winget list`; the first post-install executable verification failed because the detector did not search the per-user KiCad folder. That detection defect was fixed. The owner subsequently reports KiCad 10.0.8 version/path verification passed in the rebuilt application. **The rebuilt application was not used for a second fresh KiCad installation.** Five screenshots and one demonstration MP4 are present under `docs/evidence/`; see [the evidence index](docs/TESTING_EVIDENCE.md) for exact filenames and visually observed content. `02-post-install-dashboard.png` shows the Dashboard after installation; the installation confirmation dialog is owner-reported and is not shown in the screenshot set. The visible Windows account name in the Dependency Checker screenshot is acceptable for this private internship submission.

Reported executable path using the Windows environment variable: `%LOCALAPPDATA%\Programs\KiCad\10.0\bin\kicad.exe`.

## Requirements and development setup

Python 3.11+ is required. In PowerShell:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python main.py
```

If the Python launcher is unavailable, install Python from the official [Python for Windows downloads](https://www.python.org/downloads/windows/) page and use that interpreter to create the venv. On Ubuntu, use `python3 -m venv .venv`, `source .venv/bin/activate`, then `python -m pip install -e '.[dev]'` and `python main.py`.

## Windows 11 executable build

Install Python 3.11+ from python.org and confirm it is available (`py -0p` or an explicit interpreter path). From PowerShell at the repository root:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\build_windows.ps1 -PythonVersion 3.14 -EnvironmentPath .venv-package -OutputPath dist\windows-review-build -WorkPath build\pyinstaller-windows-review-build
```

The build script creates a clean `.venv-package` when needed, installs pinned Windows x64 build dependencies from `requirements-build.txt`, and builds with `eSimToolManager.spec`. It refuses to overwrite an existing executable. For a different installed interpreter, change `-PythonVersion` to that major.minor release (3.11 or newer) and use a new output folder.

The executable is an onedir package built locally at `dist\windows-kicad-detection-release\eSimToolManager\eSimToolManager.exe`; the `dist/` directory is excluded by `.gitignore`, so the EXE and bundled runtime are not part of the GitHub source repository. Rebuild locally using the instructions above. Distribute the complete `dist\windows-kicad-detection-release\eSimToolManager\` folder, including `_internal`; do not copy only the EXE. Run `eSimToolManager.exe` as a standard user. The application does not request administrator privileges to launch. Installing system packages may require normal platform administration, and the app reports that rather than elevating. The executable icon is built from `assets\eSimToolManager.ico`; the Qt window and taskbar load `assets\eSimToolManager.png` from PyInstaller's `_internal\assets` directory. The script refuses to overwrite an existing EXE; use a fresh `-OutputPath` and `-WorkPath` for subsequent release builds.

## Use

1. Open **Manage Tools** or **Dependency Checker** and scan all tools or one selected tool.
2. Review detected version, status, executable, and recommended action. Compatibility is not asserted without verified compatibility data.
3. Configure a path in **Settings** when an executable is not discovered. The field accepts an executable file; **Browse** opens a file picker.
4. Use **PATH configuration** to inspect entries and optionally add an existing directory to the app-scoped PATH. On Windows, changing the current user's PATH is a separate confirmed action and the entry can be undone. System PATH is not changed.
5. Export JSON or Markdown diagnostics from **Dependency Checker**. Search and export activity logs from **Activity Logs**.
6. Check updates in **Update Manager**. An unavailable result is intentional where there is no stable source. Successful and failed update attempts appear in the persistent history.

Install and update actions show the exact allowlisted command and require confirmation. Before invoking a package-changing command, the app verifies the exact package. For Windows KiCad it queries `KiCad.KiCad` from the fixed `winget` source using the executable that passed the launchability probe. A missing-package HRESULT is distinguished from source, permission, process, and output-parse failures. An unknown or failed check blocks the operation; it is never treated as success. Linux apt does not invoke `sudo`; when it lacks privileges, the app explains how to use the normal software administration workflow. Never run package operations during automated tests.

## Tests

```powershell
python -m pytest
```

Unit tests mock package-manager operations. GUI coverage uses Qt's offscreen platform and exercises seven-screen navigation, persistent theme selection, filtering, responsive window sizes, scan activity, selection-aware actions, icons, report saving/reopening, and progress/overlap handling. Tests do not install, update, or uninstall KiCad or Ngspice. See [docs/testing.md](docs/testing.md) for manual integration checks.

## Documentation

- [Design and architecture](DESIGN.md)
- [Architecture overview](docs/architecture.md)
- [Screening requirement mapping](docs/screening_requirements.md)
- [Testing and manual verification](docs/testing.md)
- [Testing evidence checklist](docs/TESTING_EVIDENCE.md)
- [Task 5 submission report](docs/SUBMISSION_REPORT.md)
- [Email draft](docs/EMAIL_DRAFT.md)
- [Installation](docs/installation.md)
- [Usage](docs/usage.md)

## Troubleshooting and limits

- **Tool missing:** check `PATH`, choose the executable in Settings, or use its official download page.
- **Windows Ngspice install is unavailable:** download and configure it manually from the official Ngspice site. The app does not fetch or extract unverified archives.
- **apt permission error:** use your normal Ubuntu software administration workflow; the app does not invoke sudo or silently elevate.
- **Update status unavailable:** Windows winget output is localized and is not parsed for versions. Linux candidate data comes from local apt package lists and may be stale.
- **winget package check:** winget has no documented structured output contract for `show`; exact availability is confirmed only when a successful response contains the requested ID as a whole token (including its metadata field or result row). A source/execution/parsing failure is reported as unknown, not as absent, and prevents installation.
- **Version compatibility unknown:** no verified compatibility database is configured.
- **PATH change:** application-scoped entries affect only this app. Current-user Windows PATH changes are optional, confirmed, and removable from Settings; other PATH entries are preserved. No system-wide PATH change is supported.
- **Cancellation:** package-manager operations are not cancellable because interruption can leave package state inconsistent. The UI prevents overlapping operations and shows progress while a task runs.
- **Platform coverage:** Linux package operations require suitable permissions; Windows and Ubuntu integration behavior still needs manual verification on clean machines.

## Project structure

`app/core` contains detection, environment, configuration, installation, update, logging, and report services. `app/platforms` contains OS adapters. `app/gui` implements the seven PySide6 screens. `app/workers` runs long operations away from the GUI thread. `tests` contains unit and offscreen GUI checks.

## Screening task

This is a prototype prepared for FOSSEE Winter Internship 2026, eSim Screening Task 5 – Automated Tool Manager (CSE). It does not claim official FOSSEE endorsement. See the requirement-by-requirement [screening mapping](docs/screening_requirements.md) for implementation and verification status. Windows Ngspice automatic installation is unsupported; eSim compatibility is unknown unless verified requirements are provided.

