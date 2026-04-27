$Action = New-ScheduledTaskAction -Execute "wscript.exe" -Argument "`"$PSScriptRoot\Silent_Start.vbs`""
$Trigger = New-ScheduledTaskTrigger -Daily -At 9am -DaysInterval 15
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 2)
Register-ScheduledTask -TaskName "SakhiHealth15DayAgent" -Action $Action -Trigger $Trigger -Settings $Settings -Description "Automated medical content ingestion every 15 days." -Force
Write-Host "Success! Sakhi Health Agent will now start automatically every 15 days at 9am."
