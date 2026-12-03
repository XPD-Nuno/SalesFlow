# Register a current-user logon task, or a Startup-folder shortcut if that fails.
# RunLevel Limited. Does not request administrator rights.

$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "common.ps1")

$Root = Get-SalesFlowRoot
$start = Join-Path $PSScriptRoot "start.ps1"
$taskName = "QuoteGroundLocal"
$argument = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$start`""
$userId = $env:USERNAME
if (-not [string]::IsNullOrWhiteSpace($env:USERDOMAIN)) {
    $userId = "$env:USERDOMAIN\$env:USERNAME"
}

$registered = $false
try {
    $action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $argument -WorkingDirectory $Root
    $trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
    $principal = New-ScheduledTaskPrincipal -UserId $userId -LogonType Interactive -RunLevel Limited
    $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -MultipleInstances IgnoreNew
    Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force | Out-Null
    $registered = $true
    Write-Output "Tarefa $taskName registada para o utilizador atual, no logon, sem elevacao."
} catch {
    Write-Output ("Nao foi possivel registar a tarefa: " + $_.Exception.Message)
}

if (-not $registered) {
    $startup = [Environment]::GetFolderPath("Startup")
    $lnk = Join-Path $startup "QuoteGroundLocal.lnk"
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($lnk)
    $shortcut.TargetPath = "powershell.exe"
    $shortcut.Arguments = $argument
    $shortcut.WorkingDirectory = $Root
    $shortcut.WindowStyle = 7
    $shortcut.Save()
    Write-Output "Atalho criado na pasta Startup: $lnk"
}

Write-Output "Corre scripts\local\start.ps1 uma vez antes do proximo logon, para criar o venv e instalar o n8n."
