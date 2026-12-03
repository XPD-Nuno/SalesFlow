# Call GET /health and POST /poll-once with X-SalesFlow-Key.
# Nao existe dry-run: /poll-once le a caixa e pode enviar o email interno de revisao
# ao comercial que reencaminhou o pedido. Nao envia email ao cliente.

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
. (Join-Path $PSScriptRoot "common.ps1")

Write-Output "Nao existe dry-run em POST /poll-once. A chamada pode enviar o email interno de revisao. Nao envia email ao cliente."

$Root = Get-SalesFlowRoot
Import-SalesFlowEnv -Root $Root
Require-EnvValue -Name "SALESFLOW_API_KEY"

try {
    $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" -TimeoutSec 10
    Write-Output ("GET /health " + ($health | ConvertTo-Json -Compress))
} catch {
    Write-Error ("GET /health falhou: " + $_.Exception.Message)
    exit 1
}

$headers = @{ "X-SalesFlow-Key" = $env:SALESFLOW_API_KEY }
try {
    $poll = Invoke-RestMethod -Method POST -Uri "http://127.0.0.1:8000/poll-once" -Headers $headers -TimeoutSec 180
    Write-Output ("POST /poll-once " + ($poll | ConvertTo-Json -Compress -Depth 5))
} catch {
    Write-Error ("POST /poll-once falhou: " + $_.Exception.Message)
    exit 1
}
