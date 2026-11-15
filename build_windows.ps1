[CmdletBinding()]
param(
    [string]$PythonVersion = "3.14",
    [string]$EnvironmentPath = ".venv-package",
    [string]$OutputPath = "dist\windows",
    [string]$WorkPath = "build\pyinstaller-windows"
)

$ErrorActionPreference = "Stop"
$projectRoot = $PSScriptRoot
Set-Location -LiteralPath $projectRoot

$pythonVersionParts = $PythonVersion.Split('.')
if ($pythonVersionParts.Count -lt 2 -or [int]$pythonVersionParts[0] -lt 3 -or ([int]$pythonVersionParts[0] -eq 3 -and [int]$pythonVersionParts[1] -lt 11)) {
    throw "PythonVersion must be 3.11 or newer."
}

$environment = Join-Path $projectRoot $EnvironmentPath
$python = Join-Path $environment "Scripts\python.exe"
$outputDirectory = Join-Path $projectRoot $OutputPath
$outputExe = Join-Path $outputDirectory "eSimToolManager\eSimToolManager.exe"
$iconPng = Join-Path $projectRoot "assets\eSimToolManager.png"
$iconIco = Join-Path $projectRoot "assets\eSimToolManager.ico"

if (-not (Test-Path -LiteralPath $iconPng) -or -not (Test-Path -LiteralPath $iconIco)) {
    throw "Application icon assets are missing. Restore assets\eSimToolManager.png and assets\eSimToolManager.ico before building."
}

if (Test-Path -LiteralPath $outputExe) {
    throw "Refusing to overwrite existing release executable: $outputExe. Move or archive that release before rebuilding."
}

if (-not (Test-Path -LiteralPath $python)) {
    $basePythonArgs = @()
    $basePythonFound = $false
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py "-$PythonVersion" -c "import sys; assert sys.version_info >= (3, 11)"
        if ($LASTEXITCODE -eq 0) {
            $basePythonArgs = @("py", "-$PythonVersion")
            $basePythonFound = $true
        }
    }
    if (-not $basePythonFound) {
        $pythonDigits = $PythonVersion.Replace('.', '')
        $candidates = @(
            (Join-Path $env:USERPROFILE "AppData\Local\Programs\Python\Python$pythonDigits\python.exe"),
            (Join-Path $env:LOCALAPPDATA "Programs\Python\Python$pythonDigits\python.exe"),
            (Join-Path $env:ProgramFiles "Python$pythonDigits\python.exe")
        )
        $basePython = $candidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
        if (-not $basePython) {
            throw "Python $PythonVersion was not found. Install it from https://www.python.org/downloads/windows/ and retry."
        }
        $basePythonArgs = @($basePython)
    }
    $launcher = $basePythonArgs[0]
    $launcherArgs = @($basePythonArgs | Select-Object -Skip 1) + @("-m", "venv", $environment)
    & $launcher @launcherArgs
    if ($LASTEXITCODE -ne 0) { throw "Could not create the build environment with Python $PythonVersion." }
}

if (-not (Test-Path -LiteralPath $python)) { throw "Build environment Python was not created at $python" }
$runtimeVersion = & $python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
if ($LASTEXITCODE -ne 0) { throw "Could not query build environment Python." }
$runtimeParts = $runtimeVersion.Trim().Split('.')
if ([int]$runtimeParts[0] -lt 3 -or ([int]$runtimeParts[0] -eq 3 -and [int]$runtimeParts[1] -lt 11)) {
    throw "Build environment uses Python $runtimeVersion; Python 3.11+ is required."
}
& $python -m pip --version | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Build environment exists but pip is unavailable. Choose a fresh EnvironmentPath rather than overwriting it." }

& $python -m pip install --disable-pip-version-check -r requirements-build.txt
if ($LASTEXITCODE -ne 0) { throw "Could not install the pinned build dependencies." }

$workPath = Join-Path $projectRoot $WorkPath
# Prevent host-injected DLL search paths (for example, application sandboxes)
# from being mistaken for application dependencies during PyInstaller analysis.
$originalPath = $env:PATH
$systemPath = @(
    (Join-Path $env:SystemRoot "System32"),
    $env:SystemRoot,
    (Join-Path $env:SystemRoot "System32\Wbem"),
    (Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0")
) | Where-Object { $_ -and (Test-Path -LiteralPath $_) }
try {
    $env:PATH = $systemPath -join ";"
    & $python -m PyInstaller --noconfirm --distpath $outputDirectory --workpath $workPath (Join-Path $projectRoot "eSimToolManager.spec")
} finally {
    $env:PATH = $originalPath
}
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }
if (-not (Test-Path -LiteralPath $outputExe)) { throw "PyInstaller returned without producing the expected executable: $outputExe" }

Write-Host "Build complete: $outputExe"
