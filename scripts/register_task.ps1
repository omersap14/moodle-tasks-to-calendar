$dir = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$action = New-ScheduledTaskAction -Execute "$dir\.venv\Scripts\pythonw.exe" -Argument '"py modules\main_sync.py" --headless --log' -WorkingDirectory $dir
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 15)
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive
$daily = New-ScheduledTaskTrigger -Daily -At 08:00
$logon = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
try {
    Register-ScheduledTask -TaskName "TasksToCalendar" -Action $action -Trigger @($daily, $logon) -Settings $settings -Principal $principal -Force -ErrorAction Stop | Out-Null
    Write-Host "Scheduled: daily 08:00 + at logon (catches up if the laptop was off)."
} catch {
    Register-ScheduledTask -TaskName "TasksToCalendar" -Action $action -Trigger $daily -Settings $settings -Principal $principal -Force | Out-Null
    Write-Host "Scheduled: daily 08:00 (catches up if the laptop was off). Logon trigger needs admin - skipped."
}
