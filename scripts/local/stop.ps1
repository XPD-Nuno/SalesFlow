# Stop the local API and n8n process trees started by start.ps1.
# taskkill /T stops child processes of the current user. No administrator rights.

$ErrorActionPreference = "Continue"
. (Join-Path $PSScriptRoot "common.ps1")

$Root = Get-SalesFlowRoot
foreach ($name in @("salesflow-api", "n8n")) {
    $pidFile = Get-PidFile -Root $Root -Name $name
    if (-not (Test-Path -LiteralPath $pidFile)) {
        Write-Output "$name sem pid"
        continue
    }
    $raw = Get-Content -LiteralPath $pidFile -TotalCount 1 -ErrorAction SilentlyContinue
    $id = 0
    if ($raw -and [int]::TryParse($raw.ToString().Trim(), [ref]$id)) {
        & taskkill.exe /PID $id /T /F
    }
    Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
    Write-Output "$name parado"
}
