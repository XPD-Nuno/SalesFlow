# Report local process state plus GET /health and the n8n health endpoint.

$ErrorActionPreference = "Continue"
$ProgressPreference = "SilentlyContinue"
. (Join-Path $PSScriptRoot "common.ps1")

$Root = Get-SalesFlowRoot
$failed = $false

foreach ($name in @("salesflow-api", "n8n")) {
    $pidFile = Get-PidFile -Root $Root -Name $name
    if (Test-PidRunning -PidFile $pidFile) {
        $raw = (Get-Content -LiteralPath $pidFile -TotalCount 1).ToString().Trim()
        Write-Output "$name a correr pid $raw"
    } else {
        Write-Output "$name parado"
        $failed = $true
    }
}

try {
    $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" -TimeoutSec 10
    Write-Output ("GET /health " + ($health | ConvertTo-Json -Compress))
} catch {
    Write-Output ("GET /health falhou: " + $_.Exception.Message)
    $failed = $true
}

try {
    $n8n = Invoke-WebRequest -Uri "http://127.0.0.1:5678/healthz" -UseBasicParsing -TimeoutSec 10
    Write-Output ("n8n http://127.0.0.1:5678/healthz " + $n8n.StatusCode)
} catch {
    Write-Output ("n8n :5678 healthz falhou: " + $_.Exception.Message)
    $failed = $true
}

if ($failed) { exit 1 }
exit 0
