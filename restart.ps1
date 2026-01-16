$ErrorActionPreference = 'Stop'

function Stop-PortProcess {
  param(
    [Parameter(Mandatory = $true)][int]$Port
  )

  $conns = @()
  try {
    $conns = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction Stop
  } catch {
    $conns = @()
  }

  foreach ($c in $conns) {
    $processId = $c.OwningProcess
    if ($processId -and $processId -ne 0) {
      try {
        Stop-Process -Id $processId -Force -ErrorAction Stop
        Write-Host "Stopped PID $processId on port $Port"
      } catch {
        Write-Host "Failed to stop PID $processId on port ${Port}: $($_.Exception.Message)"
      }
    }
  }
}

function Wait-HttpOk {
  param(
    [Parameter(Mandatory = $true)][string]$Url,
    [int]$TimeoutSeconds = 20
  )

  $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
  while ((Get-Date) -lt $deadline) {
    try {
      $r = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2 -Proxy $null
      if ($r.StatusCode -ge 200 -and $r.StatusCode -lt 500) {
        return $true
      }
    } catch {
    }
    Start-Sleep -Milliseconds 300
  }
  return $false
}

function Wait-LogContains {
  param(
    [Parameter(Mandatory = $true)][string]$Path,
    [Parameter(Mandatory = $true)][string]$Needle,
    [int]$TimeoutSeconds = 20
  )

  $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
  while ((Get-Date) -lt $deadline) {
    try {
      if (Test-Path -Path $Path) {
        $match = Select-String -Path $Path -SimpleMatch -Pattern $Needle -ErrorAction SilentlyContinue
        if ($match) {
          return $true
        }
      }
    } catch {
    }
    Start-Sleep -Milliseconds 300
  }
  return $false
}

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$marketDir = Join-Path $root 'backend\market_service'
$llmDir = Join-Path $root 'backend\llm_service'
$frontDir = Join-Path $root 'frontend'
$logDir = Join-Path $root 'logs'

New-Item -ItemType Directory -Force -Path $logDir | Out-Null

Stop-PortProcess -Port 5173
Stop-PortProcess -Port 8001
Stop-PortProcess -Port 8002

Start-Sleep -Milliseconds 600

Write-Host 'Starting market-service (8002)...'
Start-Process -WorkingDirectory $marketDir -FilePath 'python' -ArgumentList @('-m','uvicorn','app.main:app','--host','0.0.0.0','--port','8002') -RedirectStandardOutput (Join-Path $logDir 'market-service.out.log') -RedirectStandardError (Join-Path $logDir 'market-service.err.log')

Write-Host 'Starting llm-service (8001)...'
Start-Process -WorkingDirectory $llmDir -FilePath 'python' -ArgumentList @('-m','uvicorn','app.main:app','--host','0.0.0.0','--port','8001') -RedirectStandardOutput (Join-Path $logDir 'llm-service.out.log') -RedirectStandardError (Join-Path $logDir 'llm-service.err.log')

Write-Host 'Starting frontend (5173)...'
Start-Process -WorkingDirectory $frontDir -FilePath 'powershell' -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-Command','npm run dev -- --port 5173 --strictPort') -RedirectStandardOutput (Join-Path $logDir 'frontend.out.log') -RedirectStandardError (Join-Path $logDir 'frontend.err.log')


$okMarket = Wait-HttpOk -Url 'http://127.0.0.1:8002/openapi.json' -TimeoutSeconds 25
$okLlm = Wait-HttpOk -Url 'http://127.0.0.1:8001/openapi.json' -TimeoutSeconds 25
$okFront = Wait-LogContains -Path (Join-Path $logDir 'frontend.out.log') -Needle 'http://localhost:' -TimeoutSeconds 60

$marketStatus = 'NOT READY'
$llmStatus = 'NOT READY'
$frontStatus = 'NOT READY'
if ($okMarket) { $marketStatus = 'OK' }
if ($okLlm) { $llmStatus = 'OK' }
if ($okFront) { $frontStatus = 'OK' }

Write-Host "market-service: $marketStatus"
Write-Host "llm-service: $llmStatus"
Write-Host "frontend: $frontStatus"

if ($okFront) {
  Write-Host 'Open: http://localhost:5173/'
}
