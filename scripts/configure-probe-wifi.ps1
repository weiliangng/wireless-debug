param(
    [Parameter(Mandatory)][ValidatePattern('^WirelessDebug-[0-9A-Fa-f]{6}$')][string]$Ssid,
    [string]$InterfaceAlias = 'Wi-Fi 5',
    [string]$Password = '33013401',
    [switch]$Exclusive
)
$ErrorActionPreference = 'Stop'
$null = Get-NetAdapter -Name $InterfaceAlias -ErrorAction Stop
if ($Password.Length -lt 8 -or $Password.Length -gt 63) { throw 'WPA2 password must be 8..63 characters.' }
$escape = [System.Security.SecurityElement]
$ssidXml = $escape::Escape($Ssid)
$passwordXml = $escape::Escape($Password)
$xml = @"
<?xml version="1.0"?>
<WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1">
  <name>$ssidXml</name>
  <SSIDConfig><SSID><name>$ssidXml</name></SSID></SSIDConfig>
  <connectionType>ESS</connectionType><connectionMode>auto</connectionMode><autoSwitch>false</autoSwitch>
  <MSM><security>
    <authEncryption><authentication>WPA2PSK</authentication><encryption>AES</encryption><useOneX>false</useOneX></authEncryption>
    <sharedKey><keyType>passPhrase</keyType><protected>false</protected><keyMaterial>$passwordXml</keyMaterial></sharedKey>
  </security></MSM>
  <MacRandomization xmlns="http://www.microsoft.com/networking/WLAN/profile/v3"><enableRandomization>false</enableRandomization></MacRandomization>
</WLANProfile>
"@
$profileFile = Join-Path ([IO.Path]::GetTempPath()) ('wd-wifi-' + [guid]::NewGuid().ToString('N') + '.xml')
try {
    [IO.File]::WriteAllText($profileFile, $xml, [Text.UTF8Encoding]::new($false))
    & netsh.exe wlan add profile "filename=$profileFile" "interface=$InterfaceAlias" user=current
    if ($LASTEXITCODE) { throw 'Could not install probe Wi-Fi profile.' }
} finally {
    if (Test-Path -LiteralPath $profileFile) { Remove-Item -LiteralPath $profileFile }
}
if ($Exclusive) {
    # netsh labels below are from English Windows. Refuse an unrecognized list.
    $profiles = @(& netsh.exe wlan show profiles "interface=$InterfaceAlias")
    $names = @($profiles | ForEach-Object {
        if ($_ -match '^\s*(?:All User Profile|Current User Profile)\s*:\s*(.+?)\s*$') { $Matches[1] }
    })
    if ($Ssid -notin $names) { throw 'Cannot parse saved profiles; automatic connection settings were not changed.' }
    foreach ($name in $names) {
        if ($name -ne $Ssid) {
            & netsh.exe wlan set profileparameter "name=$name" "interface=$InterfaceAlias" connectionmode=manual
            if ($LASTEXITCODE) { throw "Could not disable automatic connection for '$name' on '$InterfaceAlias'." }
        }
    }
}
& netsh.exe wlan set profileparameter "name=$Ssid" "interface=$InterfaceAlias" connectionmode=auto autoSwitch=no
if ($LASTEXITCODE) { throw 'Could not set probe automatic connection.' }
& netsh.exe wlan set profileorder "name=$Ssid" "interface=$InterfaceAlias" priority=1
if ($LASTEXITCODE) { throw 'Could not prioritize probe network.' }
& netsh.exe wlan connect "name=$Ssid" "interface=$InterfaceAlias"
if ($LASTEXITCODE) { throw 'Probe connection request failed.' }
Write-Host "Configured $InterfaceAlias for $Ssid. Other adapters were not modified."
