param(
    [string]$CoreDirectory = (Join-Path $HOME '.platformio'),
    [string]$Python = '',
    [ValidateRange(1,64)][int]$Jobs = 4,
    [switch]$Clean
)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$lock=Get-Content -Raw (Join-Path $repo 'build-tools.lock.json') | ConvertFrom-Json
if(!$Python){$Python=Join-Path $CoreDirectory 'penv/Scripts/python.exe'}
if(!(Test-Path -LiteralPath $Python)){throw 'Install the pinned PlatformIO/Python tools before using the offline build.'}
foreach($package in $lock.packages.PSObject.Properties){
    $metadata=Join-Path $CoreDirectory ('packages/'+$package.Name+'/package.json')
    if(!(Test-Path -LiteralPath $metadata)){throw "Missing cached package $($package.Name). See build-tools.lock.json."}
    $installed=Get-Content -Raw $metadata | ConvertFrom-Json
    if($installed.version -ne $package.Value){throw "Cached version mismatch for $($package.Name), expected $($package.Value)"}
}
$names=@('PLATFORMIO_CORE_DIR','PLATFORMIO_SETTING_ENABLE_TELEMETRY','PLATFORMIO_SETTING_CHECK_PLATFORMIO_INTERVAL','PIP_NO_INDEX','IDF_COMPONENT_MANAGER','PYTHONPATH')
$saved=@{}
foreach($name in $names){$saved[$name]=[Environment]::GetEnvironmentVariable($name,'Process')}
try {
    $env:PLATFORMIO_CORE_DIR=$CoreDirectory
    $env:PLATFORMIO_SETTING_ENABLE_TELEMETRY='no'
    $env:PLATFORMIO_SETTING_CHECK_PLATFORMIO_INTERVAL='2147483647'
    $env:PIP_NO_INDEX='1'
    $env:IDF_COMPONENT_MANAGER='0'
    $env:PYTHONPATH=Join-Path $PSScriptRoot 'offline-no-network'
    $project=Join-Path $repo 'firmware/blackmagic'
    if($Clean){
        & $Python -m platformio run -d $project -t clean
        if($LASTEXITCODE -ne 0){throw 'Offline clean failed'}
    }
    & $Python -m platformio run -d $project -j $Jobs
    if($LASTEXITCODE -ne 0){throw 'Offline firmware build failed'}
    & $Python -m unittest discover -s (Join-Path $repo 'tests') -v
    if($LASTEXITCODE -ne 0){throw 'Offline host tests failed'}
} finally {
    foreach($name in $names){[Environment]::SetEnvironmentVariable($name,$saved[$name],'Process')}
}
