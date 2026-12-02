$ErrorActionPreference = 'Stop'
$setup = (Resolve-Path 'installer-output/ConditionMonitoring-Setup.exe').Path
$target = Join-Path $env:RUNNER_TEMP 'CM-Installer-Test'
$profile = Join-Path $env:RUNNER_TEMP 'CM-Installer-Profile'
$env:LOCALAPPDATA = $profile
$data = Join-Path $profile 'CMMonitorWeb'
New-Item -ItemType Directory -Force -Path $data | Out-Null
$sentinel = Join-Path $data 'upgrade-preserve.txt'
'preserve existing configuration and recordings' | Set-Content $sentinel
$args = @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART',('/DIR="'+$target+'"'))
for ($i=0; $i -lt 2; $i++) {
  $p=Start-Process -FilePath $setup -ArgumentList $args -Wait -PassThru
  if ($p.ExitCode -ne 0) { throw "Installer exit $($p.ExitCode)" }
  if (!(Test-Path (Join-Path $target 'ConditionMonitoring.exe'))) { throw 'Application missing' }
  if (!(Test-Path (Join-Path $target '_internal'))) { throw 'Application dependencies missing' }
  if (!(Test-Path $sentinel)) { throw 'User data missing after install/upgrade' }
}
python cm-src/tests/exe_smoke.py (Join-Path $target 'ConditionMonitoring.exe')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$uninstaller=Get-ChildItem $target -Filter 'unins*.exe' | Select-Object -First 1
if (!$uninstaller) { throw 'Uninstaller missing' }
$p=Start-Process -FilePath $uninstaller.FullName -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART' -Wait -PassThru
if ($p.ExitCode -ne 0) { throw "Uninstall exit $($p.ExitCode)" }
if (Test-Path (Join-Path $target 'ConditionMonitoring.exe')) { throw 'Application remained after uninstall' }
if (!(Test-Path $sentinel)) { throw 'User data removed during uninstall' }
'Install, reinstall, packaged server smoke and uninstall PASS'
