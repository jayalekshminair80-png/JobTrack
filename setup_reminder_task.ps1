$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $PSCommandPath
$managePy = Join-Path $projectRoot 'manage.py'
$pythonPath = (Get-Command python -ErrorAction Stop).Source
$taskName = 'JobTrack Daily Reminders'

if (-not (Test-Path $managePy)) {
    throw "Django manage.py was not found at $managePy"
}

$action = New-ScheduledTaskAction `
    -Execute $pythonPath `
    -Argument ('"{0}" send_reminders' -f $managePy) `
    -WorkingDirectory $projectRoot
$trigger = New-ScheduledTaskTrigger -Daily -At '9:00 AM'
$principal = New-ScheduledTaskPrincipal `
    -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) `
    -LogonType Interactive `
    -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 10)

Register-ScheduledTask `
    -TaskName $taskName `
    -Action $action `
    -Trigger $trigger `
    -Principal $principal `
    -Settings $settings `
    -Description 'Sends JobTrack interview and follow-up email reminders daily at 9:00 AM.' `
    -Force | Out-Null

Write-Output "Installed '$taskName' to run daily at 9:00 AM for the current Windows user."
