# eSim Automated Tool Manager

A standalone PySide6 desktop utility for detecting, checking, and managing external Electronic Design Automation (EDA) tools. The application currently supports KiCad and Ngspice, with platform-aware dependency checks, diagnostic reports, and controlled package-management operations.

## Project Overview

Setting up EDA tools can involve manually locating executables, checking installed versions, configuring environment paths, and troubleshooting missing dependencies.

This application brings these operations together in a single desktop interface, providing reliable tool detection, clear diagnostics, safe user confirmation, and reproducible reports.

## Features

- Seven desktop screens: Dashboard, Manage Tools, Dependency Checker, Update Manager, Settings, Activity Logs, and About.
- Dark theme by default, with an optional persistent light theme.
- Original circuit-inspired application icon in multiple resolutions.
- Read-only PATH inspection with missing and duplicate entry indicators.
- Application-scoped PATH configuration on Windows and Linux.
- Optional current-user PATH modification on Windows, with explicit confirmation and undo support.
- KiCad and Ngspice executable detection and version retrieval.
- Individual and combined dependency scans.
- JSON and Markdown dependency report exports.
- Searchable and exportable activity history.
- Package installation and update operations through supported package managers.
- Windows winget and Linux apt integration.
- Package verification before installation.
- Safe subprocess execution using argument arrays (`shell=False`).
- Background operations with progress feedback and operation locking.
- Context-sensitive tool actions and official download links.
- Persistent settings and operation history.

## Supported Platforms and Tools

- Windows 11
- Linux (Ubuntu/apt intended)

| Tool | Windows | Linux |
|---|---|---|
| KiCad | winget integration | apt integration |
| Ngspice | Manual installation | Executable detection |

Other operating systems can use executable detection when the tools are available on `PATH`, but package operations are unsupported.

**Compatibility note:** Verified compatibility ranges are not currently configured. The application detects installed tools but does not claim compatibility with specific eSim versions.

## Testing and Verification

The following results were reported from real Windows 11 testing:

- Automatic KiCad installation completed successfully.
- Installation was independently confirmed using `winget list`.
- An initial executable detection issue involving the per-user KiCad installation directory was identified and fixed.
- Subsequent version and executable-path verification passed for KiCad 10.0.8 in the rebuilt application.
- The rebuilt application was not used for a second fresh KiCad installation.

Five screenshots and one demonstration video are available under `docs/evidence/`.

See [Testing Evidence](https://github.com/ARUNADEVI-0716/eSim-Automated-Tool-Manager/blob/main/docs/TESTING_EVIDENCE.md) for the available evidence.

## Development Setup

**Requirements:** Python 3.11+

On Windows, open PowerShell in the project directory:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python main.py
```

On Ubuntu:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python main.py
```

## Windows Executable Build

Install Python 3.11 or newer and run the following commands from PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

.\build_windows.ps1 -PythonVersion 3.14 -EnvironmentPath .venv-package -OutputPath dist\windows-review-build -WorkPath build\pyinstaller-windows-review-build
```

The build script creates an isolated environment, installs pinned build dependencies, and generates a PyInstaller onedir package.

The complete generated application folder, including its `_internal` directory, is required when distributing the executable.

## How to Use

1. Open **Manage Tools** or **Dependency Checker**.
2. Scan all supported tools or select an individual tool.
3. Review the detected version, executable path, status, and recommendations.
4. Configure executable paths through Settings when automatic detection fails.
5. Inspect and configure application-scoped PATH entries.
6. Export dependency reports in JSON or Markdown format.
7. Review activity logs and update-operation history.
8. Use Update Manager to check for available package updates.

All package-changing operations require explicit confirmation and verification.

## Testing

Run the automated test suite using:

```bash
python -m pytest
```

The test suite includes:

- Unit tests for dependency detection and package-manager operations.
- GUI navigation and screen coverage.
- Theme persistence.
- Filtering and responsive window-size checks.
- Activity logging.
- Report saving and reopening.
- Progress and overlapping-operation handling.

Package-manager operations are mocked during automated tests. Tests do not install, update, or uninstall actual software.

See [Testing Documentation](https://github.com/ARUNADEVI-0716/eSim-Automated-Tool-Manager/blob/main/docs/testing.md) for additional details.

## Documentation

- [Design and Architecture](DESIGN.md)
- [Architecture Overview](docs/architecture.md)
- [Installation Guide](docs/installation.md)
- [Usage Guide](docs/usage.md)
- [Testing Guide](docs/testing.md)
- [Testing Evidence](docs/TESTING_EVIDENCE.md)

## Limitations

- Windows Ngspice installation currently requires manual setup.
- Verified tool compatibility ranges are not configured.
- Windows winget update versions are not reported because localized command output is not treated as a reliable version API.
- Linux apt operations may require normal system administration permissions.
- System-wide PATH modifications are not supported.
- Package-manager operations cannot be cancelled once started.
- Clean-machine integration testing is still required across supported platforms.

## Project Structure

```text
app/
├── core/       # Detection, configuration, installation,
│               # updates, logging and reporting
├── platforms/  # Platform-specific integrations
├── gui/        # PySide6 desktop interface
└── workers/    # Background operations

assets/         # Application icons and visual assets
docs/           # Documentation and testing evidence
tests/          # Unit and GUI tests
```

## Technologies Used

- Python
- PySide6
- Qt
- Windows winget
- Linux apt
- PyInstaller
- Pytest
- JSON
- Git and GitHub

---

**Project Focus:** Desktop Application Development | Python | EDA Tool Management | System Integration | Dependency Automation
