# Installation and setup

The application does not install KiCad, Ngspice, or itself. It requires Python 3.11+ for source execution and PySide6, installed through the project metadata.

## Windows 11 — run from source

From PowerShell in the project root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python main.py
```

If `py -3.11` is unavailable, install Python 3.11+ using the official [Python for Windows installer](https://www.python.org/downloads/windows/), then create the venv using the installed interpreter. Do not install or upgrade KiCad or Ngspice as part of application setup.

## Windows executable

The current onedir release is `dist\windows-kicad-detection-release\eSimToolManager\eSimToolManager.exe`. Run it as a standard user; distribute the entire `eSimToolManager` folder, including `_internal`, rather than the EXE by itself. The executable does not require administrator elevation just to start.

To reproduce a build, use a fresh output/work path when the chosen output already exists:

```powershell
.\build_windows.ps1 -PythonVersion 3.14 -EnvironmentPath .venv-package -OutputPath dist\windows-review-build -WorkPath build\pyinstaller-windows-review-build
```

The build script installs pinned build dependencies from `requirements-build.txt`; Python must be 3.11 or newer. The build process uses PyInstaller onedir mode and includes the Qt runtime and project icon resources. Existing build outputs are not overwritten.

## Ubuntu/Linux — run from source

Install a Python 3.11+ interpreter and venv support using the distribution's normal package workflow, then:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
python main.py
```

## Tool installation scope

Windows KiCad package operations use the allowlisted `KiCad.KiCad` winget identity and require explicit confirmation. Windows Ngspice automatic installation is **not supported**; download/configure it manually from the official [Ngspice download page](https://ngspice.sourceforge.io/download.html). Ubuntu apt supports the registered KiCad and Ngspice packages, subject to normal system permissions; the application never silently elevates. No eSim compatibility claim is made because verified version requirements were not supplied.
