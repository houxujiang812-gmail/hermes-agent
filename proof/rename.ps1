param($name)
$root='HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio\Capture'
$v='{a45c254e-df1c-4efd-8020-67d146a850e0},2'
foreach ($k in Get-ChildItem $root) {
  $p=Get-ItemProperty "$($k.PSPath)\Properties"
  Write-Host $k.PSChildName $p.$v
  if ($p.$v -like 'CABLE*') {
    $f="$env:RUNNER_TEMP\ren.cmd"
    "reg add `"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio\Capture\$($k.PSChildName)\Properties`" /v `"$v`" /t REG_SZ /d `"$name`" /f" | Set-Content $f
    schtasks /create /tn ren /tr $f /sc once /st 23:59 /ru SYSTEM /f; schtasks /run /tn ren; Start-Sleep 4
    Write-Host now (Get-ItemProperty "$($k.PSPath)\Properties").$v
  }
}
Restart-Service AudioEndpointBuilder -Force; Start-Service Audiosrv; Start-Sleep 5
exit 0
