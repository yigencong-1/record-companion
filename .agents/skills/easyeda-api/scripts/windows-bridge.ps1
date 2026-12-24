param([ValidateSet('start', 'status', 'stop')][string]$Action = 'status')
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ProgressPreference = 'SilentlyContinue'
$ErrorActionPreference = 'Stop'
$skillRoot = Split-Path -Parent $PSScriptRoot
$serverPath = Join-Path $PSScriptRoot 'bridge-server.mjs'
$clientPath = Join-Path $PSScriptRoot 'codex-client.mjs'
$runDirectory = Join-Path $skillRoot '.runtime'

function Find-Bridge {
    foreach ($port in 49620..49629) {
        try {
            $health = Invoke-RestMethod -Uri "http://127.0.0.1:$port/health" -TimeoutSec 1
            if ($health.service -eq 'easyeda-bridge') { return $port }
        } catch {}
    }
    return $null
}

$port = Find-Bridge
if ($Action -eq 'start' -and -not $port) {
    New-Item -ItemType Directory -Path $runDirectory -Force | Out-Null
    $nodePath = (Get-Command node.exe).Source
    $process = Start-Process -FilePath $nodePath -ArgumentList ('"' + $serverPath + '"') `
        -WorkingDirectory $skillRoot -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $runDirectory 'bridge.stdout.log') `
        -RedirectStandardError (Join-Path $runDirectory 'bridge.stderr.log')
    $deadline = [DateTime]::UtcNow.AddSeconds(5)
    do {
        Start-Sleep -Milliseconds 250
        $port = Find-Bridge
    } while (-not $port -and [DateTime]::UtcNow -lt $deadline -and -not $process.HasExited)
    if (-not $port) { throw 'Bridge failed to start; inspect .runtime/bridge.stderr.log' }
}

if ($Action -eq 'stop') {
    $processes = Get-CimInstance Win32_Process -Filter "Name = 'node.exe'" |
        Where-Object { $_.CommandLine -and $_.CommandLine.Contains($serverPath) }
    foreach ($process in $processes) { Stop-Process -Id $process.ProcessId -ErrorAction Stop }
    @{ stoppedProcessCount = @($processes).Count } | ConvertTo-Json -Compress
    exit 0
}

if (-not $port) { throw 'Bridge is not running; use -Action start' }
& node.exe $clientPath status --port $port
exit $LASTEXITCODE
