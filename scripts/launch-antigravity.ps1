# Launches Antigravity IDE with Git's bin directory (sh.exe) guaranteed on PATH
# so Produck's MCP server and Agent Plugins hooks load and capture sessions.
$ErrorActionPreference = 'Stop'

$gitBin = 'C:\Program Files\Git\bin'
$ideExe = Join-Path $env:LOCALAPPDATA 'Programs\Antigravity IDE\Antigravity IDE.exe'
$workspace = Split-Path -Parent $PSScriptRoot

if (-not (Test-Path (Join-Path $gitBin 'sh.exe'))) {
  throw "sh.exe not found at $gitBin\sh.exe"
}
if (-not (Test-Path $ideExe)) {
  throw "Antigravity IDE not found at $ideExe"
}

if (($env:PATH -split ';') -notcontains $gitBin) {
  $env:PATH = "$gitBin;$env:PATH"
}

Write-Host "Verified sh.exe: $((Get-Command sh).Source)"
Write-Host "Restarting Antigravity IDE with workspace: $workspace"

Stop-Process -Name 'Antigravity IDE' -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2
Start-Process -FilePath $ideExe -ArgumentList $workspace
