# Full automated setup & verification script for Hack the Flame 2.0 + Produck on Windows.
$ErrorActionPreference = 'Stop'

$repoRoot = Split-Path -Parent $PSScriptRoot
Push-Location $repoRoot
try {
  Write-Host "=== 1. Windows PATH setup for Produck (sh.exe) ==="
  & powershell -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'setup-produck-windows.ps1')
  if ($LASTEXITCODE -ne 0) { throw "setup-produck-windows.ps1 failed" }

  Write-Host "`n=== 2. Verify Git sh.exe ==="
  $shVersion = & 'C:\Program Files\Git\bin\sh.exe' --version
  if ($LASTEXITCODE -ne 0) { throw "sh.exe check failed (exit $LASTEXITCODE)" }
  $shVersion | Select-Object -First 1

  Write-Host "`n=== 3. Verify Produck daemon & theme ==="
  $themePath = Join-Path $env:USERPROFILE '.produck\theme.html'
  if (Test-Path $themePath) {
    $info = Get-Item $themePath
    Write-Host "Theme ready: $($info.FullName) ($($info.Length) bytes)"
  } else {
    Write-Host "Theme missing: run /draw-theme after restarting Antigravity."
  }

  Write-Host "`n=== 4. Run tests ==="
  npm test
  if ($LASTEXITCODE -ne 0) { throw "npm test failed" }

  Write-Host "`n=== 5. Run Agent Search Engine benchmark ==="
  npm run benchmark
  if ($LASTEXITCODE -ne 0) { throw "npm run benchmark failed" }

  Write-Host "`n=== 6. Run Produck doctor ==="
  $produckCmd = Join-Path $env:USERPROFILE '.produck\bin\produck.cmd'
  if (Test-Path $produckCmd) {
    & $produckCmd doctor
  } else {
    Write-Host "Produck CLI not found at $produckCmd"
  }

  Write-Host "`n=== Done ==="
} finally {
  Pop-Location
}
