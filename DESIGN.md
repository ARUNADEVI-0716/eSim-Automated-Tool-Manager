# Design: eSim Automated Tool Manager

## 1. Project overview

This is a standalone desktop utility for inspecting and managing external EDA dependencies used alongside eSim. It does not modify eSim source code.

## 2. Problem statement

Manual dependency setup makes it difficult to find executable paths, verify versions, and diagnose missing software consistently across operating systems.

## 3. Objectives

Provide truthful detection, safe user-confirmed package operations, user-scoped configuration, diagnostics, and a keyboard-operable desktop interface. Keep platform and tool definitions extensible.

## 4. Functional requirements

The prototype registers KiCad and Ngspice; scans executable presence and reported versions; supports Windows winget for KiCad and Linux apt for both tools; stores executable overrides and app-scoped PATH entries; displays diagnostics; and exports reports. On Windows, an optional, confirmed HKCU PATH entry can be removed later from the app. Update availability remains unavailable where the package manager offers no dependable parsed result. Linux update checks compare the installed version with apt's local candidate using dpkg ordering and disclose that package lists may be stale.

## 5. Non-functional requirements

Python 3.11+, typed service boundaries, argument-list subprocess execution, no shell, user confirmation, atomic JSON saves, background GUI work, and actionable failures.

## 6. System architecture

```mermaid
flowchart LR
  GUI[PySide6 GUI] --> Core[Core services]
  Core --> Registry[Tool registry]
  Core --> Detector[Executable detector]
  Core --> Environment[PATH inspector and scoped editor]
  Core --> Config[User JSON config]
  Core --> Logs[Activity log]
  Core --> Checker[Dependency checker]
  Core --> Adapter[Platform adapter]
  Adapter --> Winget[Windows winget]
  Adapter --> Apt[Linux apt]
```

## 7. Module descriptions

- `app/core/tool_registry.py`: allowlisted tool metadata and package IDs.
- `tool_detector.py`: PATH/configured executable lookup and version command.
- `environment_manager.py`: read-only PATH inspection, validated app-scoped entries, and explicitly confirmed reversible current-user Windows PATH changes. It never writes system PATH.
- `installation_manager.py`: confirmation guard, platform dispatch, post-operation verification, logging.
- `update_manager.py`: current version and cautious update status.
- `dependency_checker.py`: scan aggregation and JSON/Markdown exports.
- `configuration_manager.py`: atomic per-user JSON persistence.
- `logging_manager.py`: timestamped activity events.
- `app/platforms`: operating system identification and package adapters.
- `app/gui`: seven themed dashboard/management screens; `workers` keeps long operations off the GUI thread and emits operation state.

## 8. Data flow

The GUI requests a service operation through a QRunnable. The service calls the detector or package adapter, creates model results, writes activity events where relevant, and returns values over a Qt signal. Widgets are updated only by GUI-thread callbacks.

## 9. Installation workflow

```mermaid
sequenceDiagram
  actor User
  participant GUI
  participant Manager
  participant Adapter
  participant Detector
  User->>GUI: Select Install
  GUI->>Adapter: verify exact package metadata
  Adapter-->>GUI: available or actionable unavailable result
  GUI->>User: Show confirmation (only if available)
  User->>GUI: Confirm operation
  GUI->>Manager: install(key, confirmed=True)
  Manager->>Adapter: recheck exact package metadata
  Adapter-->>Manager: available or actionable unavailable result
  Manager->>Adapter: allowlisted package operation (only if still available)
  Adapter-->>Manager: process result
  Manager->>Detector: scan tool again
  Detector-->>Manager: verified status/version
  Manager-->>GUI: success only if verified
```

## 10. Update workflow

Update status asks the platform adapter for a comparable available version. Ubuntu uses `apt-cache policy` to read the local candidate and `dpkg --compare-versions` for Debian version ordering; the GUI warns that local package lists may be stale. Winget output is localized and not parsed as a stable version source, so Windows reports update status unavailable. A confirmed update command is still available for a detected tool, checks package metadata first, and is followed by executable verification. Attempted update results are stored in the persistent activity log and shown in Update Manager history.

## 11. Dependency checking workflow

For each registry entry, the detector validates a configured override or resolves the executable from PATH. On Windows, KiCad discovery also searches versioned per-user `%LOCALAPPDATA%\Programs\KiCad\<version>\bin` and system `%ProgramFiles%`/`%ProgramFiles(x86)%\KiCad\<version>\bin` folders for the existing `kicad.exe`. When the adjacent `kicad-cli.exe` exists, it runs the documented `kicad-cli version` command for version data while reporting the project-manager executable path. If only `kicad.exe` is available, it reads the embedded PE version resource instead of guessing flags that might open the GUI. Missing files are never reported installed. Compatibility remains unknown without verified compatibility metadata. Refresh and post-operation verification call the same detector. The GUI can scan all tools or one selected tool.

## 12. Configuration management

Settings live under `%APPDATA%/esim-tool-manager/settings.json` on Windows or `~/.config/esim-tool-manager/settings.json` otherwise. Saves use a temporary file and atomic replace. Executable overrides and PATH directories are validated before persistence. App-scoped PATH entries are applied only to this process and future launches. On Windows an optional user PATH entry is written only to `HKCU\Environment`, after action-time confirmation; undo removes only that exact entry while retaining unrelated current values. No system PATH or Linux shell profile is modified. PATH inspection reports missing and duplicate directories.

## 13. User interface architecture

The main window has navigation for Dashboard, Manage Tools, Dependency Checker, Update Manager, Settings, Activity Logs, and About. The default dark theme and optional light theme are persistent. Sidebar items use consistent Qt standard icons and accessible labels. The original circuit-inspired PNG/ICO asset appears in the Qt window/taskbar and executable, with source SVG retained under assets. Dashboard cards use semantic state text/icons, counts based only on scan results, selected-tool actions, and readable local scan times. Scrollable pages support laptop-size layouts. A shared indeterminate progress indicator and single-operation lock prevent overlapping tasks. Package operations are not cancelled because interrupting apt/winget can leave package state inconsistent. Actions return concrete results and require selection/confirmation where applicable.

## 14. Error handling

Subprocess failures include missing executable, timeout, OS error, nonzero status, and replacement-decoded output so unexpected Windows console encodings cannot crash callers. Configuration errors are surfaced, and installations count as successful only if a subsequent scan verifies the tool. The Windows adapter resolves winget through PATH, probes that resolved executable, and invokes the same path for read-only package checks and confirmed operations. KiCad availability is queried with the exact allowlisted ID `KiCad.KiCad` and fixed source `winget`. Since the winget CLI has no documented structured format for `show`, availability requires the exact ID as a whole token in stdout or stderr (including its metadata field or result row). Stable HRESULTs identify package absence, source errors, and privilege errors; other nonzero exits and unrecognized output stay unknown and block installation. Linux apt permission failures are explained without invoking sudo or elevating. Unsupported tools/platforms show official download instructions.

## 15. Security considerations

Package IDs and executable names come from the fixed per-platform registry. Package operations use fixed argument arrays with `shell=False`; no remote script execution or automatic elevation occurs. Confirmation precedes package changes. User paths are treated as file paths, not shell fragments. The Windows user PATH control is optional and scoped to the current user's registry key; undo preserves unrelated path edits. App-scoped entries do not persist into the operating system.

## 16. Testing strategy

Pytest unit tests cover version parsing/comparison, PATH inspection and mocked user-PATH rollback, config persistence, missing tools, package availability, permission denials, package command allowlisting, update source behavior, verification, exports, and logging. Qt offscreen GUI coverage checks navigation across all seven pages, theme persistence, log filtering, 900×620/1366×768/1920×1080 window sizing, tool selection/action availability, scan logging, icon rendering, saved/reopened report contents, and background progress/overlap rejection. Package manager execution is mocked. Manual testing is needed on Windows and Ubuntu for real package operations, registry broadcasts, and physical display/DPI behavior.

## 17. Known limitations

Windows update status remains unavailable because winget's localized output is not a stable version source. Linux update candidates are based on potentially stale local apt lists. Windows Ngspice remains manual because the official project distributes compressed binaries and this app does not implement a checksum-verified extraction workflow. Linux package operations require privileges and the app never elevates. No verified compatibility database exists. There is no safe package cancellation, configurable installer location, or auto-modification of Linux shell startup files. GUI startup needs a desktop and PySide6 runtime.

## 18. Future improvements

Add trustworthy Windows update metadata and a signed/checksum-verified Ngspice archive workflow, richer change history, integration tests in Windows and Ubuntu VMs, and verified compatibility declarations. Package-operation cancellation remains intentionally disabled unless a safe interruption and recovery protocol is available.
