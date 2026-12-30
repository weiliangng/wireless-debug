param(
    [ValidatePattern('^WirelessDebug-[0-9A-Fa-f]{6}$')][string]$Ssid = 'WirelessDebug-95D759',
    [string]$InterfaceAlias = 'Wi-Fi 5'
)
$ErrorActionPreference = 'Stop'
$adapter = Get-NetAdapter -Name $InterfaceAlias -ErrorAction Stop
if ($adapter.Status -eq 'Disabled') { throw "Enable '$InterfaceAlias' before connecting." }
if ((Get-NetConnectionProfile -InterfaceAlias $InterfaceAlias -ErrorAction SilentlyContinue).Name -eq $Ssid) {
    Write-Host "$InterfaceAlias is already connected to $Ssid."
    return
}
# netsh 'show networks' may use a stale scan cache after a probe reboot. Ask
# Native WLAN to refresh this adapter only; leave all other interfaces alone.
if (-not ('WirelessDebug.NativeWlanScan' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
namespace WirelessDebug {
    public static class NativeWlanScan {
        [DllImport("wlanapi.dll")]
        public static extern uint WlanOpenHandle(uint version, IntPtr reserved, out uint negotiated, out IntPtr handle);
        [DllImport("wlanapi.dll")]
        public static extern uint WlanScan(IntPtr handle, ref Guid iface, IntPtr ssid, IntPtr ie, IntPtr reserved);
        [DllImport("wlanapi.dll")]
        public static extern uint WlanCloseHandle(IntPtr handle, IntPtr reserved);
    }
}
'@
}
[uint32]$version = 0
[IntPtr]$handle = [IntPtr]::Zero
$opened = [WirelessDebug.NativeWlanScan]::WlanOpenHandle(2, [IntPtr]::Zero, [ref]$version, [ref]$handle)
if ($opened -ne 0) { throw "Native WLAN could not open (Windows error $opened)." }
try {
    [Guid]$interfaceGuid = $adapter.InterfaceGuid
    $scan = [WirelessDebug.NativeWlanScan]::WlanScan($handle, [ref]$interfaceGuid,
        [IntPtr]::Zero, [IntPtr]::Zero, [IntPtr]::Zero)
    if ($scan -ne 0) { Write-Warning "Wi-Fi scan returned Windows error $scan; checking the existing list." }
} finally { [void][WirelessDebug.NativeWlanScan]::WlanCloseHandle($handle, [IntPtr]::Zero) }
$scanDeadline = [DateTime]::UtcNow.AddSeconds(12)
do {
    $networks = (& netsh.exe wlan show networks "interface=$InterfaceAlias") -join "`n"
    if ($networks.Contains($Ssid)) { break }
    Start-Sleep -Milliseconds 500
} until ([DateTime]::UtcNow -ge $scanDeadline)
if (-not $networks.Contains($Ssid)) { throw "Probe AP '$Ssid' is not visible on '$InterfaceAlias'. Check ESP32 power/boot." }
& netsh.exe wlan connect "name=$Ssid" "interface=$InterfaceAlias"
if ($LASTEXITCODE) { throw "Could not connect '$InterfaceAlias' using the saved '$Ssid' profile." }
$deadline = [DateTime]::UtcNow.AddSeconds(20)
do {
    if ((Get-NetConnectionProfile -InterfaceAlias $InterfaceAlias -ErrorAction SilentlyContinue).Name -eq $Ssid) {
        Write-Host "Connected $InterfaceAlias to $Ssid. Other adapters were not changed."
        return
    }
    Start-Sleep -Milliseconds 500
} until ([DateTime]::UtcNow -ge $deadline)
throw "The connection request was accepted but '$InterfaceAlias' has not joined '$Ssid'."
