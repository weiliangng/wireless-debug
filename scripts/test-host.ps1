param([string]$Python = 'python')
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot
& $Python -m unittest discover -s (Join-Path $repo 'tests') -v
if ($LASTEXITCODE -ne 0) { throw 'Host tests failed' }
