[CmdletBinding()]
param(
    [int]$Port = 8000,
    [switch]$NoBrowser,
    [switch]$Update
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$DataRoot = Join-Path $env:LOCALAPPDATA "ROG\workbench"
$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$PidFile = Join-Path $DataRoot "workbench.pid"
$StdoutLog = Join-Path $DataRoot "server.log"
$StderrLog = Join-Path $DataRoot "server-error.log"

if ($Port -lt 1 -or $Port -gt 65535) { throw "Port must be between 1 and 65535." }
New-Item -ItemType Directory -Force -Path $DataRoot | Out-Null

$CreatedVenv = $false
if (-not (Test-Path $VenvPython)) {
    $PythonCommand = Get-Command py -ErrorAction SilentlyContinue
    if ($PythonCommand) {
        $Version = & py -3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
        if ($LASTEXITCODE -ne 0 -or [version]$Version -lt [version]"3.13") {
            throw "Python 3.13+ is required. Install a supported Python version and retry."
        }
        & py -3 -m venv (Join-Path $RepoRoot ".venv")
    } else {
        $PythonCommand = Get-Command python -ErrorAction SilentlyContinue
        if (-not $PythonCommand) { throw "Python 3.13+ is required. Install Python and retry." }
        $Version = & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
        if ($LASTEXITCODE -ne 0 -or [version]$Version -lt [version]"3.13") {
            throw "Python 3.13+ is required; found $Version."
        }
        & python -m venv (Join-Path $RepoRoot ".venv")
    }
    if ($LASTEXITCODE -ne 0) { throw "Failed to create the project virtual environment." }
    $CreatedVenv = $true
}

& $VenvPython -c "import sys; assert sys.version_info >= (3,13), sys.version"
if ($LASTEXITCODE -ne 0) { throw "The existing .venv does not use Python 3.13+; remove .venv and rerun." }

if ($CreatedVenv -or $Update) {
    Write-Host "Installing ROG workbench dependencies..."
    & $VenvPython -m pip install -e $RepoRoot
    if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed." }
}

$Listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $Port)
try {
    $Listener.Start()
    $Listener.Stop()
} catch {
    try { $Listener.Stop() } catch {}
    throw "Port $Port is already in use. Stop the existing ROG workbench or choose another port with -Port."
}

if (Test-Path $PidFile) {
    $OldPid = 0
    [void][int]::TryParse((Get-Content $PidFile -Raw), [ref]$OldPid)
    if ($OldPid -gt 0 -and (Get-Process -Id $OldPid -ErrorAction SilentlyContinue)) {
        throw "A ROG workbench process may already be running (PID $OldPid). Run scripts\stop_workbench_windows.ps1 first."
    }
    Remove-Item $PidFile -Force
}

$env:ROG_WORKBENCH_PORT = "$Port"
$env:ROG_WORKBENCH_HOME = $DataRoot
$Process = Start-Process -FilePath $VenvPython -ArgumentList @("-m", "fog_simulation.workbench.cli") -WorkingDirectory $RepoRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput $StdoutLog -RedirectStandardError $StderrLog
Set-Content -Path $PidFile -Value $Process.Id -Encoding ascii

$Url = "http://127.0.0.1:$Port"
$Healthy = $false
for ($i = 0; $i -lt 60; $i++) {
    if ($Process.HasExited) { break }
    try {
        $Health = Invoke-RestMethod -Uri "$Url/api/health" -TimeoutSec 1
        if ($Health.status -eq "ok") { $Healthy = $true; break }
    } catch {}
    Start-Sleep -Milliseconds 500
}

if (-not $Healthy) {
    if (-not $Process.HasExited) { Stop-Process -Id $Process.Id -Force }
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
    $Details = ""
    if (Test-Path $StderrLog) { $Details += Get-Content $StderrLog -Raw }
    if (Test-Path $StdoutLog) { $Details += Get-Content $StdoutLog -Raw }
    throw ("ROG workbench failed to start. Logs: " + $StderrLog + [Environment]::NewLine + $Details)
}

if (-not $NoBrowser) { Start-Process $Url }
Write-Host ""
Write-Host "ROG workbench is ready: $Url" -ForegroundColor Green
Write-Host "Process ID: $($Process.Id)"
Write-Host "Data directory: $DataRoot"
Write-Host "Server logs: $StdoutLog"
Write-Host "To stop: .\scripts\stop_workbench_windows.ps1"
