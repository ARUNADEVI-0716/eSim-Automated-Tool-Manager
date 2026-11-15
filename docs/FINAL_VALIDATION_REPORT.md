# Final Validation and Submission Report

**Project:** eSim Automated Tool Manager  
**Audit date:** 2026-11-15  
**Scope:** Windows environment inspection, source integration audit, isolated/mocked behavior checks, automated tests, and final packaged release smoke test. No KiCad or Ngspice package operation, elevation, real PATH edit, or registry edit was performed.

**Current binary:** `dist\windows-kicad-detection-release\eSimToolManager\eSimToolManager.exe` (2,222,843 bytes; built 2026-11-15 18:30:35 local time (+05:30); SHA-256 `ACE5DCA74F7FA987C22391A5C09B4922FD1411790E9C83F5F95366BA143B2DCF`).

**Current owner-reported status:** 58 automated tests passed; Windows 11 testing confirmed the initial KiCad installation and winget inventory, recorded the first post-install verification failure, and then reported KiCad 10.0.8 path/version detection passing in the rebuilt app. No second fresh install was performed by the rebuilt app. This report combines the earlier technical audit history and the latest owner-supplied integration results; the later dated sections supersede earlier verification gaps.

**Evidence status:** five PNG screenshots and `esim-tool-manager-demo.mp4` are present in `docs/evidence/` and indexed in [TESTING_EVIDENCE.md](TESTING_EVIDENCE.md). All five PNGs were visually reviewed. `02-post-install-dashboard.png` shows the post-install Dashboard; the installation confirmation is owner-reported and was not captured in the screenshots. The visible Windows account name in the Dependency Checker image is acceptable for this private internship submission. The MP4 exists, but playback was not reviewed here.

## Earlier integration audit result (before the owner-reported real-world install)

The source has a good safety baseline: it uses fixed package identifiers, argument-array subprocess calls with `shell=False`, explicit confirmation for package changes, no silent elevation, post-operation verification, and user-scoped settings. The current Windows environment has neither a detectable KiCad nor Ngspice executable. Its `winget` command resolves to a WindowsApps alias that cannot launch.

That environment exposed a screening-relevant defect: before this audit, `WindowsAdapter.manager_available()` treated any `winget` path returned by `shutil.which()` as usable. The source now performs a cached, bounded `--version` launch probe, requires exact package-ID metadata from a successful `winget show` response, displays manager availability, and labels unsupported update platforms explicitly. Regression tests cover these behaviors. The final onedir release has now been rebuilt from the audited source and launched successfully. An initial build inherited unrelated host DLL search paths and failed at QtWidgets startup; the build script now sanitizes PATH for PyInstaller analysis and supports a distinct work path. That failed attempt was preserved separately.

## Actual Windows environment

| Check | Observed result |
|---|---|
| OS | Windows host reports `Microsoft Windows NT 10.0.26300.0` (the session identifies this as Windows 11). |
| Default `python` | Python 3.10.11 at `%LOCALAPPDATA%\Programs\Python\Python310\python.exe`. |
| Python launcher | `py -0p` reports no registered Python installations. |
| Project test/build interpreter | `.venv-package` reports Python 3.14.10; it was used for this audit's tests and meets the project's 3.11+ requirement. |
| KiCad | Not found by `ToolDetector` on effective PATH; `kicad.exe` and `kicad-cli.exe` are not command-resolvable; checked common Program Files locations, uninstall registration keys, and App Paths keys yielded no KiCad entry. No executable path or version was available. |
| Ngspice | Not found by `ToolDetector` on effective PATH; `ngspice.exe` and `ngspice_con.exe` are not command-resolvable; checked common Program Files locations, uninstall registration keys, and App Paths keys yielded no Ngspice entry. No executable path or version was available. |
| winget in audit shell | `Get-Command` and `where.exe` resolve `%LOCALAPPDATA%\Microsoft\WindowsApps\winget.exe`. Launching it with `--version` failed in that managed shell with Windows error `WinError 1920` (“The file cannot be accessed by the system”). This was an execution-context limitation; it does not override the owner's later live Windows 11 winget test results below. |
| App Installer package inventory | `Get-AppxPackage Microsoft.DesktopAppInstaller` returned Access Denied. No elevation was attempted, so package installation state could not be determined from that inventory. |
| Tool-specific environment variables | No variables matching KiCad, Ngspice, or winget were present in the current process environment. |

The scans reflect the current process PATH and the default detector configuration. They are not proof that tool files do not exist in arbitrary user-selected folders or inaccessible locations.

## Defects found and changes made

1. **Dead winget execution alias was reported as available.** The host had a resolvable WindowsApps alias, but the process could not start. The source now checks that the resolved executable runs `--version`, caches the result for the process lifetime, and uses a three-second bound. The Settings platform label now distinguishes an available manager from an unavailable one.
2. **Any non-empty successful winget output counted as package availability.** The source now requires the returned `Id:` field to exactly match the fixed, allowlisted package ID, case-insensitively. Unrelated or unexpected output is treated as unavailable.
3. **Unsupported update platforms had a generic unavailable status.** The source now reports unsupported platform distinctly; unavailable manager and unknown update source remain distinct messages.
4. **Disabled installation actions conflated unsupported platforms with a temporarily unavailable manager.** The Settings platform label, missing-tool guidance, and disabled-action tooltip now identify the manager as unavailable and give a manual path when applicable.

These fixes affect the source tree. They are included in the final release binary described below.

## Source behavior and safety checks

- **Configured executable paths:** An invalid configured path returns `Configuration error`; a configured existing test executable is invoked directly. If it returns unrecognized version text, the scan reports `Unknown` with an explanatory message rather than claiming installation/version success.
- **Missing tools:** The actual default scan reports KiCad and Ngspice as `Missing`; the tool detector message identifies PATH/configuration as the search sources.
- **Unavailable package manager:** The source-level Windows adapter now returns unavailable when the command cannot launch. Installation stops before package availability or installation commands. Windows Ngspice has no package identity and remains manual-only.
- **Updates:** A verified update candidate is reported as `Update available`; equal versions as `Up to date`; an older candidate as `No newer package candidate found`. An unsupported platform, unavailable manager, unverified installed version, uncomparable candidate, or source with unknown availability is reported as unavailable with a reason. Windows winget update discovery remains explicitly unknown because the app does not parse localized winget tables. Ubuntu apt candidates come from local package lists and may be stale.
- **PATH:** Effective PATH inspection reports entries without writing them. App-scoped PATH entries are persisted in configuration. Windows user PATH add/remove requires explicit confirmation and targets HKCU only; mocked registry tests demonstrate exact-entry removal while preserving unrelated entries appended after the add. Real Windows PATH and registry values were not changed or rollback-tested.
- **Subprocess behavior:** The shared runner passes argument lists to `subprocess.run` with `shell=False`, validates argument type/NULs, applies timeouts, and converts command-not-found, OS-start, timeout, and nonzero-exit outcomes to failure results. Detector output without a parseable version is classified as unknown. Package IDs are selected from the fixed tool registry; unregistered IDs are rejected. Package installation/update requires a `confirmed=True` call, and the GUI displays a confirmation prompt and command preview before invoking it. Linux code does not call `sudo` and refuses package operations when its privilege check fails.
- **Verification limitation:** All operation-level checks are unit tests with mocks or isolated temporary files. No installer, updater, live package-source query, or real PATH mutation was executed.

## Automated verification

- `python -m compileall -q app tests` using `.venv-package` — **passed**.
- `.venv-package\Scripts\python.exe -m pytest -q --basetemp=.pytest-final-audit -p no:cacheprovider` — **40 passed**.
- The 32 tests previously reported for V2 remain covered; this audit added regression coverage for winget launchability, exact package metadata, unsupported/update outcome classification, manager availability/help text, and configured executable paths with unexpected version output.
- All package manager/install/update calls in the automated suite are mocked; test results do not demonstrate successful real-world package operations.

## Final Windows release build and smoke test

- **Build command:** `.\build_windows.ps1 -PythonVersion 3.14 -EnvironmentPath .venv-package -OutputPath dist\windows-final -WorkPath build\pyinstaller-windows-final`
- **Build result:** PyInstaller 6.22.3 on Windows 11, Python 3.14.10, PySide6 6.12.0; onedir build completed. The final folder contains the executable, `_internal` runtime, custom icon asset, Qt DLLs, and `PySide6\plugins\platforms\qwindows.dll`.
- **Build isolation fix:** PyInstaller previously discovered unrelated DLLs from the host-injected PATH (including `ucrtbase.dll` and API-set DLLs) and the app failed with `ImportError: DLL load failed while importing QtWidgets`. `build_windows.ps1` now invokes PyInstaller with a Windows-system-only PATH and a selectable work path. The final analysis has no Codex injected DLL paths, no bundled `ucrtbase.dll`, and no bundled API-set DLLs. The failed first output was preserved at `dist/windows-final-attempt1`; earlier releases were not removed.
- **Launch:** The final executable remained running after launch and exposed the title `eSim Automated Tool Manager`. A second desktop-launched instance was also navigable. No administrator elevation was requested.
- **Seven-screen check:** Dashboard, Manage Tools, Dependency Checker, Update Manager, Settings, Activity Logs, and About were navigated in the packaged GUI. The dashboard and dependency table showed KiCad and Ngspice as Missing. A real dependency rescan completed and recorded both as Missing in activity logs.
- **Theme check:** The packaged GUI switched from Dark to Light and recorded “Light theme saved” in Activity Logs. The app’s original Dark preference was restored after the check.
- **winget status caveat:** The packaged GUI, launched in the desktop session, displayed `winget (available)`. In the audit PowerShell context, the same WindowsApps alias fails to launch with WinError 1920. The packaged GUI therefore was not observed in the unavailable state in this desktop context. Automated GUI regression coverage mocks an unlaunchable manager and verifies that the Settings label and action guidance say unavailable; that mock does not prove the packaged app's unavailable branch in the live desktop environment.
- **Report export:** The packaged Dependency Checker opened its native Save Report dialog. Computer-use automation could not target the separate native dialog fields, so no report file was saved through the packaged GUI. The export implementation remains covered by the passing automated report-export tests.
- **Shortcut:** `%USERPROFILE%\OneDrive\Desktop\eSimToolManager - Shortcut.lnk` was updated and read back. Its target was the then-current final EXE and its working directory/icon were verified at that build stage.
- **No package install/update/uninstall was attempted.**

## Original Task 5 requirement mapping

Statuses use the requested categories: **Fully implemented**, **Partially implemented**, **Unsupported**, and **Not verified**. “Implemented” describes source capability and available automated evidence; it does not imply a live package transaction was tested.

| Task 5 requirement | Status | Implementation and evidence | Remaining gap |
|---|---|---|---|
| 1. Installation management: OS detection, KiCad/Ngspice detection, version/path reporting | **Partially implemented** | `app/platforms/`, `app/core/tool_detector.py`; actual scan on this Windows host returned Missing for both tools. Configured invalid paths and fake executable output are covered by tests. | No installed tool was available to verify real executable/version behavior. Detection is PATH/configuration based rather than a full filesystem inventory. |
| 1. Package manager and package availability checks | **Partially implemented** | Fixed IDs in `app/core/tool_registry.py`; exact package checks in `app/platforms/windows.py` and `app/platforms/linux.py`; mock tests cover availability and rejection. Final release includes the Windows launchability check and exact ID validation. | The audit shell could not launch the WindowsApps winget alias, but the packaged GUI's desktop context reported it available. The packaged unavailable branch was not forced. Apt and live package sources were not queried. |
| 1. Install, progress, failures, post-install verification, logging | **Partially implemented** | `app/core/installation_manager.py`, platform adapters, `app/workers/background_worker.py`; confirmations, status reporting, post-scan verification, and operation logs are implemented. | At the time of this original audit, no real installation was run. The owner later completed one real KiCad install and confirmed it with winget; its initial post-install scan failed and was fixed, as documented in the later addenda. Windows Ngspice automatic installation remains unsupported/manual. No real package-manager progress stream is shown; progress is indeterminate. |
| 1. Security and unsupported-operation handling | **Fully implemented** | Allowlisted IDs; `shell=False`; confirmations; no privilege escalation; official links and explicit unsupported messages. | Do not interpret mock coverage as a real package transaction. |
| 2. Installed and available version discovery | **Partially implemented** | `app/core/update_manager.py`; Linux apt candidate lookup and Debian comparison; Windows source deliberately reports unknown. Mock tests cover newer/equal/older candidate status and unknown source. | Windows update discovery is unavailable; apt lists can be stale. Neither live update source was queried. |
| 2. Confirmed update, post-update verification, history | **Partially implemented** | GUI confirmation, operation manager verification, persistent activity history, and Update Manager history table are implemented. | Update attempts and post-update version change were not exercised against a real package manager. |
| 3. Executable-path configuration and user preferences | **Fully implemented** | `app/core/configuration_manager.py`, GUI Settings; JSON settings are user-scoped and atomically written; executable overrides are validated; theme/log preferences persist. | Real installation paths were absent; a clean-user profile was not used in this audit. |
| 3. Environment variables and PATH management | **Partially implemented** | `app/core/environment_manager.py`; PATH inspection, app-only entries, explicit confirmed Windows user PATH add/remove, exact-entry undo; mocked registry test preserves unrelated entries. | Does not manage arbitrary tool-specific environment variables or installer destinations. Real Windows registry notification and rollback remain unverified; system PATH is intentionally untouched. |
| 4. Dependency checker: executable, version, missing/error classification | **Fully implemented** | `app/core/dependency_checker.py` and `tool_detector.py`; actual missing detection and tests for invalid/missing/configured/unparseable output. JSON/Markdown export is tested. | Real KiCad/Ngspice version output and compatibility are unavailable on this host. |
| 4. Compatibility, diagnostics, recommendations | **Partially implemented** | Diagnostics and actionable recommendations are present; compatibility is left unknown when no verified matrix exists. | No verified eSim compatibility matrix is configured, so incompatible-version classification cannot be asserted. |
| 5. Seven-screen PySide6 interface and actions | **Fully implemented** | `app/gui/main_window.py`; the final packaged executable was navigated through all seven screens. Existing GUI tests and the user's prior manual verification provide additional coverage. | No packaged GUI install/update was run. The native report Save dialog opened, but automation could not target its fields to complete an export. |
| 5. Logs, filters, report export, history | **Fully implemented** | Activity log search/export/confirmed clear; persistent operation and update history; JSON/Markdown dependency reports. | File-dialog workflows were not manually repeated during this audit; underlying report/export behavior is automated-tested. |
| 5. Responsiveness, background work, cancellation | **Partially implemented** | QRunnable background operations, progress state, and conflict prevention are tested. Package operations deliberately are not cancelled mid-transaction. | Real slow external commands, GUI shutdown during a package transaction, physical DPI/keyboard behavior need manual verification. |

## Remaining real-world testing

- Install or expose a valid KiCad and Ngspice installation in a disposable Windows account and verify executable paths/version output. Do not use this audit host for package installation without separate authorization.
- Resolve the environment-context difference between the shell's WinError 1920 and the packaged GUI's `winget (available)` result. The mocked unavailable branch is tested; the live packaged branch should be checked in an environment where winget launchability is known.
- Complete a packaged GUI JSON or Markdown export from a standard user session; the native Save dialog could not be driven by the available automation target.
- On a disposable profile, validate HKCU PATH add, environment notification, undo, and process restart. Do not change system PATH.
- On Ubuntu, verify apt availability, stale-list warnings, non-root permission messaging, actual installed-version detection, and package-source behavior. Real package operations should be limited to a disposable VM/snapshot with explicit authorization.
- Test the latest packaged binary at physical Windows scaling and from a standard user account.

## Submission readiness and blockers

**Assessment at the time of this earlier audit:** the release was build-complete, with the shell/desktop winget context difference and native Save dialog as verification caveats. That report predates the later user-confirmed KiCad installation and executable-detection fix recorded below. See the dated addenda for current results.

No system PATH, registry, or OS setting was modified by the development audit. The application theme was temporarily switched to Light for smoke testing, then restored to Dark. The project owner later performed the real KiCad installation described below.

## Winget availability fix and rebuilt release (2026-11-15)

### Root cause and diagnostics

- The previous Windows adapter first checked whether the winget WindowsApps alias could run, but the metadata query then invoked the literal command name `winget` instead of the already-resolved executable path. This made discovery and execution use different resolution paths.
- The old availability code also mapped every nonzero exit and every unrecognized response to “the exact package was not found.” Thus launch failures, source faults, permission errors, decoding failures, and output format changes all appeared as false package absence. The output parser inspected only stdout and accepted only an English `Id:` label.
- The exact triggering condition from the user's packaged-app run cannot be distinguished retrospectively: the old adapter collapsed these outcomes into one message and did not persist the raw query exit code/output. The confirmed root cause is this invalid failure classification, with executable-path mismatch and brittle output parsing as concrete pathways. The current shell cannot reproduce the live WindowsApps launch, so no narrower claim is made.
- This execution shell resolves `winget` to `%LOCALAPPDATA%\Microsoft\WindowsApps\winget.exe`, but a read-only `winget --version` attempt fails at process start with Windows “file cannot be accessed by the system.” Therefore no live source query was made in this audit shell. The user's reported PowerShell `winget --version`, `search`, and `list` results remain external real-world evidence, not results independently reproduced by this build run.
- Microsoft documents `winget show` metadata such as Name, Id, Version, and source selection, but does not document a structured JSON output option for `show`. The implementation therefore uses the exact allowlisted ID and fixed source query, requires that ID to appear as an exact whole token in successful output (including metadata/result rows and stdout/stderr), and does not treat a successful exit alone as proof. Stable winget HRESULTs distinguish package/manifest absence (`0x8A150014`, `0x8A150017`), source failures, and administrator-required errors. Other command failures and unrecognized successful output remain unknown and block installation. Subprocess output decoding now replaces invalid byte sequences instead of raising during capture. See [Microsoft `show` command documentation](https://learn.microsoft.com/windows/package-manager/winget/show) and [winget return codes](https://github.com/microsoft/winget-cli/blob/master/doc/windows/package-manager/winget/returnCodes.md).

### Code and regression verification

- `app/platforms/windows.py`: reuse the resolved, launch-probed winget path for read-only package checks and package operations; fixed package and source arguments remain `KiCad.KiCad`/`winget`; exact identity check, stable error classification, and unknown-safe failure behavior.
- `app/utils/command_runner.py`: replacement decoding for subprocess output while preserving argument-array execution and `shell=False`.
- `tests/test_improvements.py`: coverage for normal, ANSI-colored, localized/spacing, banner, manifest, and case variations; exact-ID rejection; package-not-found/source/permission/unknown failures; and unlaunchable winget.
- `tests/test_core.py`: asserts safe subprocess flags and resilient text capture.
- `tests/test_ui_refinements.py`: mocked positive package availability reaches the `Confirm install` dialog; declining it does not invoke install.
- `README.md`, `DESIGN.md`, `docs/screening_requirements.md`, and `docs/testing.md` document the behavior and current live-test limitation.
- `.venv-package\Scripts\python.exe -m compileall -q app tests` — **passed**.
- `.venv-package\Scripts\python.exe -m pytest -q --basetemp=.pytest-winget-release -p no:cacheprovider` — **54 passed**.
- GUI regressions also verify a source error is shown as “Package check not confirmed,” not package absence, and that no package-changing operation follows.

### New Windows package

- **Final build command:** `build_windows.ps1 -PythonVersion 3.14 -EnvironmentPath .venv-package -OutputPath dist\windows-winget-fix-release -WorkPath build\pyinstaller-windows-winget-fix-release`.
- **Build:** PyInstaller 6.22.3, Python 3.14.10, Windows 11; final onedir build completed at **2026-11-15 17:30:10 local time (+05:30)**.
- **Executable:** `dist\windows-winget-fix-release\eSimToolManager\eSimToolManager.exe` (2,218,507 bytes).
- **SHA-256:** `A9902841A048DCE1628CB8F15CD67212DF7E393163BA46C72550970550A9686F`.
- **Packaged launch:** final executable started as a normal process, remained running after 8 seconds, and reported window title `eSim Automated Tool Manager`. The Qt `qwindows.dll` platform plugin and packaged application PNG icon were present. The process was closed normally. Launch test used a project-local isolated APPDATA path, not the user's settings/activity log.
- **Install confirmation:** covered by the new GUI regression test with a mocked successful exact availability result; the test observed `Confirm install` and declined. No real package operation ran. The live packaged-app check against winget could not be run because the alias was not executable from this shell; manual testing is still required in the user's PowerShell/desktop session to see the live KiCad confirmation flow. Actual KiCad installation remains untested and was not attempted.
- **Desktop shortcut:** `%USERPROFILE%\OneDrive\Desktop\eSimToolManager - Shortcut.lnk` was read back after the final update; target and icon point to the final executable and working directory points to its containing folder.
- **Previous release preservation:** the existing release was preserved under `dist\windows-final-before-winget-fix`. One initial rebuild attempt failed because Windows had a handle on the prior output directory; the complete build was then produced at the new path above. No previous build was deleted.

### Release assessment

The source regression is fixed under mocked Windows CLI output/error conditions, the full 54-test suite passes, the final packaged executable builds and launches, and the desktop shortcut points to it. **Submission readiness: ready for controlled manual verification of the live winget path; not yet evidence that KiCad installation works.** Before treating package availability as verified, manually run the app on the user's Windows desktop, click Install for missing KiCad, check the live source response and confirmation prompt, then cancel. Do not confirm the package-changing operation unless installation is separately intended. No KiCad or Ngspice install/update/uninstall was attempted; real source connectivity, Windows locale output, and actual installation remain unverified.

## KiCad detection and post-install verification fix (2026-11-15)

### Root cause

- `app/core/tool_registry.py` listed only `kicad-cli`/`kicad-cli.exe`; `ToolDetector` searched PATH and configured overrides only. It did not look in standard Windows KiCad install folders and did not recognize `kicad.exe`. Thus the reported per-user application path was invisible to both Refresh Scan and the post-install scan.
- `kicad-cli version` is the documented command for KiCad version output. The project-manager `kicad.exe` is a GUI app, so invoking it with a guessed version flag could launch a window or hang. The detector now uses an adjacent `kicad-cli.exe version` when present; if only `kicad.exe` is available, it reads the PE version resource without launching the GUI.
- The current automation host redirects `%LOCALAPPDATA%` into an app-container directory. A read-only check of that resolved location did not find the user-reported installation path; consequently no live scan of the existing KiCad installation could be performed here. The reported KiCad 10.0.8 evidence is user supplied, not independently reproduced.

### Changes and test results

- `app/core/tool_detector.py`: discovery now checks PATH, configured paths, dynamic version folders under `%LOCALAPPDATA%\Programs\KiCad`, `%ProgramFiles%\KiCad`, and `%ProgramFiles(x86)%\KiCad`, plus non-versioned `bin` layouts. It validates file existence before attempting detection, sorts version folders numerically, uses the sibling CLI for actual version output, and safely falls back to embedded product-version metadata for `kicad.exe`.
- `app/core/tool_registry.py`: includes `kicad.exe` as a Windows KiCad executable candidate while retaining `kicad-cli` support.
- `tests/test_core.py`: added temporary-folder regressions for future per-user version folders, system-wide ProgramFiles discovery, custom configured GUI path, actual CLI version parsing, and post-operation rescan through the same detector. Tests use temporary fixtures and mocked commands; no real KiCad files were changed.
- `README.md`, `DESIGN.md`, `docs/screening_requirements.md`, and `docs/testing.md`: documented standard install discovery and the KiCad version probe strategy.
- Python compilation — **passed**.
- `.venv-package\Scripts\python.exe -m pytest -q --basetemp=.pytest-kicad-release -p no:cacheprovider` — **58 passed**.

### Rebuilt Windows executable

- **Build command:** `build_windows.ps1 -PythonVersion 3.14 -EnvironmentPath .venv-package -OutputPath dist\windows-kicad-detection-release -WorkPath build\pyinstaller-windows-kicad-detection-release`.
- **Build:** PyInstaller 6.22.3, Python 3.14.10, Windows 11, onedir; executable timestamp **2026-11-15 18:30:35 local (+05:30)**.
- **Executable:** `dist\windows-kicad-detection-release\eSimToolManager\eSimToolManager.exe` (2,222,843 bytes).
- **SHA-256:** `ACE5DCA74F7FA987C22391A5C09B4922FD1411790E9C83F5F95366BA143B2DCF`.
- **Packaged launch:** ran as a normal process, remained alive after 8 seconds with title `eSim Automated Tool Manager`; bundled Qt platform plugin was present. The process was closed normally.
- **Desktop shortcut:** `%USERPROFILE%\OneDrive\Desktop\eSimToolManager - Shortcut.lnk` was updated and read back to verify the target, working directory, and icon point to this rebuilt executable.
- **Safety:** no KiCad/Ngspice install, update, uninstall, or file modification was performed. The existing winget allowlist and confirmation-before-change workflow remain in place.

**Verification status at that build run:** the discovery and version paths passed mocked regression tests, and the rebuilt GUI launched. The owner-side KiCad installation was not visible through that app-container execution context. The owner later reported successful detection by the rebuilt app in the subsequent section. This sequence does not establish a second installation or change the package-operation history.

## Owner-confirmed final Windows 11 integration results

The project owner supplied these real-world results for this submission. The original winget installation and the later scanner-fix verification are separate events:

- Platform Windows 11; winget v1.29.380.
- Missing KiCad and missing Ngspice detection passed.
- Exact package discovery for `KiCad.KiCad` and the installation confirmation dialog passed.
- One automatic KiCad installation completed through the application; `winget list --id KiCad.KiCad --exact` independently confirmed KiCad 10.0.8.
- The initial post-install scan failed because the scanner did not find the per-user `%LOCALAPPDATA%\Programs\KiCad\10.0\bin\kicad.exe` path. The path is written using the standard Windows environment variable.
- The executable discovery defect was fixed. The owner subsequently reports KiCad 10.0.8 version/path verification passed in the rebuilt application, along with Dependency Checker and Activity Logs.
- The rebuilt application **was not used for a second fresh KiCad installation**.
- Owner-reported automated tests: **58 passed**. Five screenshots and one video are present; see [TESTING_EVIDENCE.md](TESTING_EVIDENCE.md) for visually verified content and evidence scope. No screenshot is cited as visual proof of the installation confirmation dialog.

This owner-provided test evidence supersedes the earlier statement that a final user-side detection check was still pending. It does not change the fact that the development app-container could not independently access the owner-side installation path.

## Current submission disposition

The project is prepared for private-repository submission: documentation, screening mapping, evidence index, email draft, and report are included; generated build/test files and binaries under `dist/` are excluded by `.gitignore`. The executable is built locally and is not included in the source repository. During documentation preparation, Python 3.14.10 `pip check` reported no broken requirements, Python compilation passed, and all 58 tests passed. This workspace has no `.git` directory and no GitHub remote, so repository privacy, uploaded content, and collaborator invitation have not been verified. Do not describe it as published. Windows Ngspice automatic installation is unsupported, Linux live integration remains unverified, and eSim compatibility is not asserted without verified version requirements.

