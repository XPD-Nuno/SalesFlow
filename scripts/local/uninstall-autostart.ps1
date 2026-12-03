# Remove the current-user logon task and the Startup-folder shortcut, if present.

$ErrorActionPreference = "Continue"
$taskName = "QuoteGroundLocal"
Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue
$startup = [Environment]::GetFolderPath("Startup")
$lnk = Join-Path $startup "QuoteGroundLocal.lnk"
if (Test-Path -LiteralPath $lnk) {
    Remove-Item -LiteralPath $lnk -Force
    Write-Output "Atalho Startup removido: $lnk"
}
Write-Output "Autostart removido (tarefa $taskName e atalho na pasta Startup, se existiam)."
