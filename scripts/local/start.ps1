# Start the quoting API and n8n on loopback. No administrator rights, no global npm install.
# Windows PowerShell 5.1. Logs go under data\ (gitignored).

$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "common.ps1")

$Root = Get-SalesFlowRoot
Set-Location -LiteralPath $Root
Import-SalesFlowEnv -Root $Root
Require-EnvValue -Name "SALESFLOW_API_KEY"
Require-EnvValue -Name "N8N_ENCRYPTION_KEY"

# The workflow expression falls back to the in-network service name. Force the local API.
$env:SALESFLOW_BASE_URL = "http://localhost:8000"
$env:N8N_HOST = "localhost"
$env:N8N_PORT = "5678"
$env:N8N_PROTOCOL = "http"
$env:N8N_LISTEN_ADDRESS = "127.0.0.1"
$env:WEBHOOK_URL = "http://localhost:5678/"
$env:GENERIC_TIMEZONE = "Europe/Lisbon"
$env:TZ = "Europe/Lisbon"
$env:N8N_DIAGNOSTICS_ENABLED = "false"
$env:N8N_BLOCK_ENV_ACCESS_IN_NODE = "false"
$env:N8N_SECURE_COOKIE = "false"
$env:N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS = "false"
$env:PYTHONUNBUFFERED = "1"

if ([string]::IsNullOrWhiteSpace($env:N8N_USER_FOLDER)) {
    $env:N8N_USER_FOLDER = Join-Path (Join-Path $Root "data") "n8n"
} elseif ($env:N8N_USER_FOLDER.Contains("%LOCALAPPDATA%")) {
    $env:N8N_USER_FOLDER = $env:N8N_USER_FOLDER.Replace("%LOCALAPPDATA%", $env:LOCALAPPDATA)
}
if (-not (Test-Path -LiteralPath $env:N8N_USER_FOLDER)) {
    New-Item -ItemType Directory -Path $env:N8N_USER_FOLDER | Out-Null
}

$venvPython = Join-Path (Join-Path $Root ".venv") "Scripts\python.exe"
if (-not (Test-Path -LiteralPath $venvPython)) {
    $base = Find-Python314
    if (-not $base) {
        Write-Error "Python 3.14 nao esta no PATH. Instala a versao per-user em python.org (Install for me only) ou ve docs/LOCAL.md, incluindo o pacote embeddable."
        exit 1
    }
    & $base -m venv (Join-Path $Root ".venv")
    if ($LASTEXITCODE -ne 0) {
        Write-Error "python -m venv falhou. O instalador per-user de python.org inclui venv; o zip embeddable nao."
        exit $LASTEXITCODE
    }
}

$stamp = Join-Path (Join-Path $Root ".venv") ".requirements-stamp"
$requirements = Join-Path $Root "requirements.txt"
$needPip = -not (Test-Path -LiteralPath $stamp)
if (-not $needPip) {
    $needPip = (Get-Item -LiteralPath $requirements).LastWriteTimeUtc -gt (Get-Item -LiteralPath $stamp).LastWriteTimeUtc
}
if ($needPip) {
    & $venvPython -m pip install --upgrade pip
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $venvPython -m pip install -r $requirements
    if ($LASTEXITCODE -ne 0) {
        Write-Error "pip install falhou. Ve docs/LOCAL.md: instalador per-user em python.org, ou o pacote embeddable."
        exit $LASTEXITCODE
    }
    Set-Content -LiteralPath $stamp -Value "ok" -Encoding ascii
}

$localDir = $PSScriptRoot
$n8nEntry = Join-Path (Join-Path (Join-Path $localDir "node_modules") "n8n") "bin\n8n"
$packageJson = Join-Path $localDir "package.json"
$needNpm = -not (Test-Path -LiteralPath $n8nEntry)
if (-not $needNpm) {
    $needNpm = (Get-Item -LiteralPath $packageJson).LastWriteTimeUtc -gt (Get-Item -LiteralPath $n8nEntry).LastWriteTimeUtc
}
if ($needNpm) {
    $npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if (-not $npm) { $npm = Get-Command npm -ErrorAction SilentlyContinue }
    if (-not $npm) {
        Write-Error "npm nao esta no PATH. O Node v24 ja instalado chega; nao uses uma instalacao global nova."
        exit 1
    }
    Write-Output "A instalar n8n 1.123.89 dentro de scripts/local (sem instalacao global). Precisa de rede."
    Push-Location -LiteralPath $localDir
    try {
        & $npm.Source install
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    } finally {
        Pop-Location
    }
}
if (-not (Test-Path -LiteralPath $n8nEntry)) {
    Write-Error "Nao encontrei node_modules\n8n\bin\n8n depois do npm install."
    exit 1
}

$node = Get-Command node.exe -ErrorAction SilentlyContinue
if (-not $node) { $node = Get-Command node -ErrorAction SilentlyContinue }
if (-not $node) {
    Write-Error "node nao esta no PATH."
    exit 1
}

function Start-Logged([string]$File, [string[]]$ArgumentList, [string]$Name) {
    $pidFile = Get-PidFile -Root $Root -Name $Name
    if (Test-PidRunning -PidFile $pidFile) {
        Write-Output "$Name ja esta a correr."
        return
    }
    $data = Join-Path $Root "data"
    $outLog = Join-Path $data ($Name + ".log")
    $errLog = Join-Path $data ($Name + ".err.log")
    if (Test-Path -LiteralPath $outLog) { Remove-Item -LiteralPath $outLog -Force }
    if (Test-Path -LiteralPath $errLog) { Remove-Item -LiteralPath $errLog -Force }
    $proc = Start-Process -FilePath $File -ArgumentList $ArgumentList -WorkingDirectory $Root -WindowStyle Hidden -RedirectStandardOutput $outLog -RedirectStandardError $errLog -PassThru
    Set-Content -LiteralPath $pidFile -Value $proc.Id -Encoding ascii
    Write-Output "$Name pid $($proc.Id)"
}

Start-Logged -File $venvPython -ArgumentList @("-m", "uvicorn", "mvp.api:app", "--host", "127.0.0.1", "--port", "8000") -Name "salesflow-api"
Start-Logged -File $node.Source -ArgumentList @($n8nEntry) -Name "n8n"
Write-Output "API http://127.0.0.1:8000  n8n http://localhost:5678"
Write-Output "Logs em data\salesflow-api.log, data\salesflow-api.err.log, data\n8n.log e data\n8n.err.log"
