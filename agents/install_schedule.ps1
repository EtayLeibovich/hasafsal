# Registers the three agents in Windows Task Scheduler (current user, no admin needed).
#   .\agents\install_schedule.ps1           # install / reinstall
#   .\agents\install_schedule.ps1 -Remove   # uninstall
param([switch]$Remove)

$ErrorActionPreference = "Stop"
$Main = Split-Path -Parent $PSScriptRoot
$Names = "HaSafsal-1-Update", "HaSafsal-2-Ideas", "HaSafsal-3-Builder"

foreach ($n in $Names) { Unregister-ScheduledTask -TaskName $n -Confirm:$false -ErrorAction SilentlyContinue }
if ($Remove) { Write-Host "Removed."; return }

# StartWhenAvailable: if the computer was off at the planned time, run as soon as it is on.
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Hours 2) -MultipleInstances IgnoreNew

# 1 - updater: every hour from 14:00 to 02:00 (league games end in the evening)
$pyw = Join-Path $Main ".venv\Scripts\pythonw.exe"
$a1 = New-ScheduledTaskAction -Execute $pyw -Argument "agents\update.py" -WorkingDirectory $Main
$t1 = New-ScheduledTaskTrigger -Daily -At 14:00
$t1.Repetition = (New-ScheduledTaskTrigger -Once -At 14:00 -RepetitionInterval (New-TimeSpan -Hours 1) `
    -RepetitionDuration (New-TimeSpan -Hours 12)).Repetition
Register-ScheduledTask -TaskName $Names[0] -Action $a1 -Trigger $t1 -Settings $settings `
    -Description "HaSafsal: fetch finished Ligat Ha'Al games and rebuild the site" | Out-Null

# 2 and 3 - Claude agents, through lab.ps1
$lab = Join-Path $Main "agents\lab.ps1"
function New-LabAction($cmd) {
    New-ScheduledTaskAction -Execute "powershell.exe" `
        -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$lab`" $cmd" -WorkingDirectory $Main
}
Register-ScheduledTask -TaskName $Names[1] -Action (New-LabAction "ideas") `
    -Trigger (New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 10:00) -Settings $settings `
    -Description "HaSafsal: ideas agent adds 3 ideas to agents\IDEAS.md" | Out-Null
Register-ScheduledTask -TaskName $Names[2] -Action (New-LabAction "build") `
    -Trigger (New-ScheduledTaskTrigger -Daily -At 12:00) -Settings $settings `
    -Description "HaSafsal: builder agent builds the oldest approved idea in the lab" | Out-Null

Get-ScheduledTask -TaskName "HaSafsal-*" | ForEach-Object {
    $info = $_ | Get-ScheduledTaskInfo
    "{0,-22} next run: {1}" -f $_.TaskName, $info.NextRunTime
}
