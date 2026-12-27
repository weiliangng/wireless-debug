param([string]$Dashboard = (Join-Path $PSScriptRoot '../../scv2-dashboard'))
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot
$python = Join-Path $Dashboard '.venv/Scripts/python.exe'
& $python -m unittest discover -s (Join-Path $repo 'tests') -v
if ($LASTEXITCODE -ne 0) { throw 'Host tests failed' }
