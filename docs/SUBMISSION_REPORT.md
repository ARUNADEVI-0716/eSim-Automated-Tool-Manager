# eSim Automated Tool Manager

## FOSSEE Winter Internship 2026 – eSim Screening Task 5

### Problem statement

Setting up eSim's external EDA dependencies can require users to locate executable files, determine whether tools are installed, inspect their versions, and diagnose configuration or package-manager failures. These steps are easy to perform inconsistently and difficult to summarize for troubleshooting.

### Proposed solution

The eSim Automated Tool Manager is a standalone PySide6 desktop application that detects KiCad and Ngspice, displays executable paths and versions, provides dependency reports and activity history, and offers constrained package-manager workflows where supported. Installation/update actions use fixed allowlisted package IDs, exact availability checks, user confirmation, subprocess argument arrays with `shell=False`, post-operation detection, and activity logging. It never silently elevates privileges or changes system-wide PATH.

### Architecture

- **PySide6 GUI (`app/gui`)**: seven screens for Dashboard, Manage Tools, Dependency Checker, Update Manager, Settings, Activity Logs, and About.
- **Core services (`app/core`)**: tool registry and detector, configuration/environment managers, dependency reporting, installation/update orchestration, and activity logging.
- **Platform adapters (`app/platforms`)**: Windows winget and Linux apt integrations, with platform-specific capabilities and safety checks.
- **Worker layer (`app/workers`)**: background operations keep long-running tasks off the GUI thread.
- **Models/utilities (`app/models`, `app/utils`)**: scan/results structures, version parsing, and safe subprocess execution.

### Implemented features

- KiCad and Ngspice detection, version display, executable configuration, individual/combined scans, and actionable missing-tool guidance.
- Windows per-user and system KiCad directory discovery, including versioned installation folders; custom configured paths and PATH discovery remain supported.
- Exact `KiCad.KiCad` availability checks from winget source `winget`, explicit confirmation, post-operation verification, and history. Windows Ngspice automatic installation is unsupported and remains manual.
- Linux apt package workflows for the registered tools, with permission failures reported without privilege escalation.
- JSON/Markdown dependency exports, searchable activity logs, persistent settings/theme preference, read-only PATH inspection, and optional confirmed user-PATH add/undo.
- Seven-screen dark-first UI with optional light theme and background progress/overlap protection.

### Testing and validation

- **Automated:** Python compilation passed; 58 unit/offscreen GUI tests passed. Tests include Windows KiCad install-folder fixtures, configured paths, version parsing, post-operation rescanning, package allowlisting/availability, confirmation gating, reports, logs, settings, and UI behavior.
- **Windows 11 manual results reported by the project owner:** missing KiCad and Ngspice detection passed; winget v1.29.380 found `KiCad.KiCad`; the installation confirmation appeared; the first application-driven KiCad 10.0.8 installation completed and was independently confirmed by `winget list --id KiCad.KiCad --exact`.
- **Initial defect and correction:** after that first installation, the application's post-install scanner reported KiCad Missing because it did not search the per-user KiCad folder or recognize `kicad.exe`. The detector was fixed and rebuilt. The owner reports that the rebuilt application then detected KiCad 10.0.8 and its executable path; Dependency Checker and Activity Logs also passed.
- **No second fresh installation was performed with the rebuilt application.** The owner's reported path is `%LOCALAPPDATA%\Programs\KiCad\10.0\bin\kicad.exe`.
- Manual Windows results above are owner-reported; the screenshots and video are supporting artifacts, while the automated suite is separate. The evidence files and observed contents are indexed in [TESTING_EVIDENCE.md](TESTING_EVIDENCE.md). `02-post-install-dashboard.png` shows the post-install Dashboard. The installation confirmation dialog is owner-reported and was not captured in the screenshots. The visible Windows account name in the Dependency Checker screenshot is acceptable for this private internship submission.
- The final binary was built locally with PyInstaller and launched successfully by the development workflow. It is generated under `dist/`, which `.gitignore` excludes, and **is not included in the GitHub source repository**. Reproduce it locally using `build_windows.ps1` as described in the README. Current executable: `dist\windows-kicad-detection-release\eSimToolManager\eSimToolManager.exe` (onedir; distribute its complete containing folder). SHA-256: `ACE5DCA74F7FA987C22391A5C09B4922FD1411790E9C83F5F95366BA143B2DCF`.

### Known limitations

- **Windows Ngspice automatic installation is not supported.** Users install it manually and configure/detect its executable.
- eSim/KiCad/Ngspice compatibility is **not asserted** because verified eSim version requirements and a compatibility matrix were not provided.
- Windows winget update-version discovery is unknown; localized output is not treated as a trustworthy version API.
- Linux integration has automated coverage but still needs real Ubuntu desktop and package-manager testing.
- Physical DPI/accessibility review across target displays remains useful. See the evidence index for each screenshot's observed contents.

### Conclusion

The project provides a reproducible, safety-conscious dependency manager with automated coverage and owner-reported Windows 11 integration results. The initial KiCad post-install detection failure is documented, the detector was corrected and rebuilt, and the owner reports that KiCad 10.0.8 is now detected by the rebuilt application. The submission does not claim a second installation test, Windows Ngspice automatic installation, or unverified eSim compatibility.
