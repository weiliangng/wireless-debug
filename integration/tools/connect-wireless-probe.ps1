param(
    [string]$InterfaceAlias = 'Wi-Fi 5',
    [string]$ProfileName = 'WirelessDebug-95D759',
    [string]$ProbeAddress = '192.168.4.1',
    [int]$Port = 2345
)

$ErrorActionPreference = 'Stop'

function Get-ProbeRoute {
    $network = Get-NetConnectionProfile -InterfaceAlias $InterfaceAlias -ErrorAction SilentlyContinue
    if (-not $network -or $network.Name -ne $ProfileName) { return }
    $routeInfo = @(Find-NetRoute -RemoteIPAddress $ProbeAddress -ErrorAction SilentlyContinue)
    $routeInfo | Where-Object {
        $_.InterfaceAlias -eq $InterfaceAlias -and $_.IPAddress -like '192.168.4.*'
    } | Select-Object -First 1
}

$adapter = Get-NetAdapter -Name $InterfaceAlias -ErrorAction Stop
if ($adapter.Status -eq 'Disabled') {
    throw "Enable the USB adapter '$InterfaceAlias' before debugging."
}

if (-not (Get-ProbeRoute)) {
    Write-Host "Connecting $InterfaceAlias to $ProfileName..."
    & "$env:SystemRoot/System32/netsh.exe" wlan connect "name=$ProfileName" "interface=$InterfaceAlias"
    if ($LASTEXITCODE -ne 0) {
        throw "Cannot connect '$InterfaceAlias' to the saved '$ProfileName' Wi-Fi profile."
    }
    $deadline = [DateTime]::UtcNow.AddSeconds(20)
    do {
        Start-Sleep -Milliseconds 500
        $source = Get-ProbeRoute
    } until ($source -or [DateTime]::UtcNow -ge $deadline)
    if (-not $source) {
        throw "ESP32 unavailable: power the probe and join '$ProfileName' on '$InterfaceAlias'."
    }
}

$source = Get-ProbeRoute
$client = [System.Net.Sockets.TcpClient]::new()
try {
    $client.Client.Bind([System.Net.IPEndPoint]::new([System.Net.IPAddress]::Parse($source.IPAddress), 0))
    $connection = $client.ConnectAsync($ProbeAddress, $Port)
    if (-not $connection.Wait(5000)) {
        throw "ESP32 GDB port ${ProbeAddress}:$Port did not respond. Check probe power and Wi-Fi."
    }
    $null = $connection.GetAwaiter().GetResult()
    Write-Host "GDB reachable at ${ProbeAddress}:$Port via $InterfaceAlias ($($source.IPAddress))."
} finally {
    $client.Dispose()
}
