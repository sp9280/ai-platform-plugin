# Ensures Git's sh.exe is on the current user's PATH so Antigravity can start
# the Produck MCP server and capture hooks (both invoke `sh`).
$ErrorActionPreference = 'Stop'

$gitBin = 'C:\Program Files\Git\bin'
if (-not (Test-Path (Join-Path $gitBin 'sh.exe'))) {
  throw "Expected sh.exe at $gitBin\sh.exe. Install Git for Windows or adjust `$gitBin."
}

$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
$parts = @()
if ($userPath) {
  $parts = $userPath -split ';' | Where-Object { $_ -ne '' }
}

if ($parts -notcontains $gitBin) {
  $updated = ($parts + $gitBin) -join ';'
  [Environment]::SetEnvironmentVariable('Path', $updated, 'User')
  Write-Host "Added $gitBin to User PATH."
} else {
  Write-Host "$gitBin is already in User PATH."
}

Write-Host "`nNext steps:"
Write-Host "1. Restart Antigravity completely so it inherits the updated PATH and loads Produck's MCP server + hooks."
Write-Host "2. In a new session, run: npm test ; npm run benchmark (3+ real captured tool calls)."
Write-Host "3. Run /produck:save-workflow and approve Produck's save dialog."
