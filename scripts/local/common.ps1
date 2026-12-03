# Helpers for the no-admin local runtime. Windows PowerShell 5.1.
# Dot-source from scripts in this folder. Do not print secret values.

Set-StrictMode -Version 2.0

function Get-SalesFlowRoot {
    return (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
}

function Import-SalesFlowEnv {
    param(
        [Parameter(Mandatory = $true)][string]$Root
    )
    $path = Join-Path $Root ".env"
    if (-not (Test-Path -LiteralPath $path)) {
        throw "Falta o ficheiro .env na raiz do clone. Copia .env.example para .env e preenche so neste PC."
    }
    Get-Content -LiteralPath $path -Encoding UTF8 | ForEach-Object {
        $line = $_.Trim()
        if ($line.Length -eq 0 -or $line.StartsWith("#")) {
            return
        }
        $idx = $line.IndexOf("=")
        if ($idx -lt 1) {
            return
        }
        $name = $line.Substring(0, $idx).Trim()
        $value = $line.Substring($idx + 1).Trim()
        if ($value.Length -ge 2) {
            $quote = $value.Substring(0, 1)
            if (($quote -eq '"' -or $quote -eq "'") -and $value.EndsWith($quote)) {
                $value = $value.Substring(1, $value.Length - 2)
            }
        }
        [Environment]::SetEnvironmentVariable($name, $value, "Process")
    }
}

function Get-PidFile {
    param(
        [Parameter(Mandatory = $true)][string]$Root,
        [Parameter(Mandatory = $true)][string]$Name
    )
    $data = Join-Path $Root "data"
    if (-not (Test-Path -LiteralPath $data)) {
        New-Item -ItemType Directory -Path $data | Out-Null
    }
    return (Join-Path $data ($Name + ".pid"))
}

function Test-PidRunning {
    param(
        [Parameter(Mandatory = $true)][string]$PidFile
    )
    if (-not (Test-Path -LiteralPath $PidFile)) {
        return $false
    }
    $raw = Get-Content -LiteralPath $PidFile -TotalCount 1 -ErrorAction SilentlyContinue
    if (-not $raw) {
        return $false
    }
    $id = 0
    if (-not [int]::TryParse($raw.ToString().Trim(), [ref]$id)) {
        return $false
    }
    return $null -ne (Get-Process -Id $id -ErrorAction SilentlyContinue)
}

function Find-Python314 {
    $launchers = @()
    $pyExe = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($pyExe) { $launchers += $pyExe.Source }
    $py = Get-Command py -ErrorAction SilentlyContinue
    if ($py -and ($launchers -notcontains $py.Source)) { $launchers += $py.Source }
    foreach ($launcher in $launchers) {
        $lines = @(& $launcher -3.14 -c "import sys; print(sys.executable)" 2>&1)
        if ($LASTEXITCODE -eq 0) {
            $exe = ($lines | Where-Object { $_ -and ($_.ToString().Trim().Length -gt 0) } | Select-Object -Last 1)
            if ($exe) {
                $path = $exe.ToString().Trim()
                if (Test-Path -LiteralPath $path) {
                    return $path
                }
            }
        }
    }
    foreach ($name in @("python.exe", "python3.exe", "python", "python3")) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if (-not $cmd) { continue }
        $lines = @(& $cmd.Source -c "import sys; print('{0}.{1}'.format(sys.version_info[0], sys.version_info[1]))" 2>&1)
        if ($LASTEXITCODE -ne 0) { continue }
        $ver = ($lines | Select-Object -Last 1).ToString().Trim()
        if ($ver -eq "3.14") {
            return $cmd.Source
        }
    }
    return $null
}

function Require-EnvValue {
    param(
        [Parameter(Mandatory = $true)][string]$Name
    )
    $value = [Environment]::GetEnvironmentVariable($Name, "Process")
    if ([string]::IsNullOrWhiteSpace($value)) {
        throw "Define $Name no .env deste PC. Nao escrevas o valor no git."
    }
}
