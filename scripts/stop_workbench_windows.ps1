$ErrorActionPreference = "Stop"
$DataRoot = Join-Path $env:LOCALAPPDATA "ROG\workbench"
$PidFile = Join-Path $DataRoot "workbench.pid"

if (-not (Test-Path $PidFile)) {
    Write-Host "No ROG workbench PID file found; the server may already be stopped."
    exit 0
}

$ServerPid = 0
if (-not [int]::TryParse((Get-Content $PidFile -Raw), [ref]$ServerPid) -or $ServerPid -le 0) {
    Remove-Item $PidFile -Force
    throw "Invalid ROG workbench PID file. Removed the invalid file; verify no server remains."
}

$ProcessInfo = Get-CimInstance Win32_Process -Filter "ProcessId = $ServerPid" -ErrorAction SilentlyContinue
if ($ProcessInfo -and $ProcessInfo.CommandLine -match "fog_simulation\.workbench\.cli") {
    Stop-Process -Id $ServerPid -Force
    Write-Host "Stopped ROG workbench (PID $ServerPid)." -ForegroundColor Green
} elseif ($ProcessInfo) {
    throw "PID $ServerPid no longer identifies the ROG workbench; refusing to stop an unrelated process."
} else {
    Write-Host "ROG workbench process is already stopped."
}
Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
