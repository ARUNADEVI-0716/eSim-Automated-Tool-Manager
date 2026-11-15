# Usage

1. Launch with `python main.py` from the project root or open the packaged `eSimToolManager.exe` from the complete onedir distribution folder.
2. Use **Dashboard** for the environment summary or **Manage Tools** for per-tool status and actions. Choose **Scan**/ **Refresh Scan** to run discovery; the app reports Missing, Installed/verified, configuration error, verification failure, or unknown states.
3. The Windows KiCad detector checks PATH/configured paths and versioned per-user and system installation folders. It reports the `kicad.exe` project-manager path and uses adjacent `kicad-cli.exe version` to retrieve the version where possible. Configure a custom executable in **Settings** if the tool is installed elsewhere.
4. Use **Dependency Checker** to export JSON or Markdown reports. Use **Activity Logs** to search/filter and export history.
5. Windows KiCad **Install** first performs an exact allowlisted package check against source `winget`; a successful check is followed by an explicit confirmation dialog. No operation is started unless confirmed. Windows Ngspice automatic installation is unsupported; use manual installation and configure its executable path.
6. **Settings** stores application preferences per user. PATH inspection is read-only by default. Adding a path to app-only PATH or Windows user PATH requires explicit action; user PATH changes are undoable. System PATH is not modified.

The app does not assert that a particular KiCad or Ngspice version is compatible with eSim unless verified version requirements are provided. See [testing.md](testing.md) for owner-reported manual evidence and remaining checks.
