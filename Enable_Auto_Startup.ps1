$Action = New-ScheduledTaskAction -Execute "wscript.exe" -Argument "`"$PSScriptRoot\Silent_Start.vbs`""
$Trigger = New-ScheduledTaskTrigger -AtLogOn
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 0)
Register-ScheduledTask -TaskName "SakhiHealthAgent" -Action $Action -Trigger $Trigger -Settings $Settings -Description "Automatically starts the maternal health scraper on login." -Force
Write-Host "Success! Sakhi Health Agent will now start automatically whenever you log in."
