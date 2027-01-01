$ErrorActionPreference='Continue'
$d = Join-Path $env:RUNNER_TEMP 'vbcable'; New-Item -ItemType Directory $d | Out-Null
Invoke-WebRequest https://download.vb-audio.com/Download_CABLE/VBCABLE_Driver_Pack45.zip -OutFile "$d.zip"
if (-not (Test-Path "$d.zip")) { Invoke-WebRequest https://download.vb-audio.com/Download_CABLE/VBCABLE_Driver_Pack43.zip -OutFile "$d.zip" }
Expand-Archive "$d.zip" $d
Get-ChildItem $d | Select-Object Name | Format-Table | Out-String | Write-Host
Get-ChildItem $d -Filter *.cat | ForEach-Object {
  $c = (Get-AuthenticodeSignature $_.FullName).SignerCertificate
  if ($c) { $f = "$d\$($_.BaseName).cer"; [IO.File]::WriteAllBytes($f, $c.Export('Cert')); certutil -addstore -f TrustedPublisher $f | Out-Null; Write-Host "trusted $($c.Subject)" }
}
foreach ($h in 'HKLM:','HKCU:') { foreach ($sub in '','\NonPackaged') {
  $k="$h\SOFTWARE\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone$sub"
  if (-not (Test-Path $k)) { New-Item -Force $k | Out-Null }
  Write-Host 'consent was' $h $sub (Get-ItemProperty $k).Value; Set-ItemProperty $k Value Allow } }
Set-Service Audiosrv -StartupType Automatic; Start-Service AudioEndpointBuilder; Start-Service Audiosrv
$p = Start-Process "$d\VBCABLE_Setup_x64.exe" -ArgumentList '-i','-h' -WorkingDirectory $d -PassThru
if (-not $p.WaitForExit(120000)) { Write-Host 'setup still running after 120 s'; $p.Kill() } else { Write-Host "setup exit $($p.ExitCode)" }
Start-Sleep 5
Restart-Service AudioEndpointBuilder -Force; Start-Service Audiosrv; Start-Sleep 5
Get-Service Audiosrv,AudioEndpointBuilder | Format-Table | Out-String | Write-Host
Get-PnpDevice -Class AudioEndpoint,MEDIA -ErrorAction SilentlyContinue | Format-Table -AutoSize | Out-String | Write-Host
exit 0
