$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$PortProbe = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, 0)
$PortProbe.Start()
$Port = ([System.Net.IPEndPoint]$PortProbe.LocalEndpoint).Port
$PortProbe.Stop()
$PidFile = Join-Path $env:LOCALAPPDATA "ROG\workbench\workbench.pid"

try {
    & (Join-Path $PSScriptRoot "start_workbench_windows.ps1") -Port $Port -NoBrowser
    if ($LASTEXITCODE -ne 0) { throw "Windows launcher returned a non-zero exit code." }
    if (-not (Test-Path $PidFile)) { throw "Windows launcher did not create its PID file." }

    $ServerPid = [int](Get-Content $PidFile -Raw)
    $Health = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/api/health" -TimeoutSec 5
    if ($Health.status -ne "ok") { throw "Windows launcher health endpoint returned an unexpected response." }

    & (Join-Path $PSScriptRoot "stop_workbench_windows.ps1")
    $Deadline = (Get-Date).AddSeconds(10)
    while ((Get-Process -Id $ServerPid -ErrorAction SilentlyContinue) -and (Get-Date) -lt $Deadline) {
        Start-Sleep -Milliseconds 200
    }
    if (Get-Process -Id $ServerPid -ErrorAction SilentlyContinue) {
        throw "Windows launcher stop script did not terminate PID $ServerPid."
    }
    if (Test-Path $PidFile) { throw "Windows launcher stop script left a stale PID file." }

    Write-Host "Windows launcher start/health/stop smoke test passed."
} finally {
    if (Test-Path $PidFile) {
        $ServerPid = 0
        [void][int]::TryParse((Get-Content $PidFile -Raw), [ref]$ServerPid)
        if ($ServerPid -gt 0) {
            $Info = Get-CimInstance Win32_Process -Filter "ProcessId = $ServerPid" -ErrorAction SilentlyContinue
            if ($Info -and $Info.CommandLine -match "fog_simulation\.workbench\.cli") {
                Stop-Process -Id $ServerPid -Force -ErrorAction SilentlyContinue
            }
        }
        Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
    }
}
