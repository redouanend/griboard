# Acceptance run of the scenario prompt (S07), see docs/recette/README.md.
#   .\scripts\recette.ps1                 # every docs/recette/scenarios/NN-*.json
#   .\scripts\recette.ps1 -Numeros 1,5    # only some statements
#   .\scripts\recette.ps1 -SansCaptures   # validation and report only
# 1. validates the scenarios (quick summary), 2. takes 3 captures per scenario with Playwright
# (answer bar closed, except during a question, as the student sees it),
# one scenario at a time (limited memory), 3. writes docs/recette/RAPPORT.md.
param(
    [int[]]$Numeros = @(),
    [switch]$SansCaptures
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$api = Join-Path $root "api"
$web = Join-Path $root "web"
$scenarios = Join-Path $root "docs\recette\scenarios"
$captures = Join-Path $web "e2e\captures\recette"

$files = @()
if (Test-Path $scenarios) {
    $files = Get-ChildItem $scenarios -Filter "*.json" | Where-Object { $_.Name -match '^\d{2}-' } | Sort-Object Name
}
if ($Numeros.Count -gt 0) {
    $files = $files | Where-Object { $Numeros -contains [int]$_.Name.Substring(0, 2) }
}
Write-Host "Scenarios: $($files.Count)"

# 1. Validation (also rewritten in the report at the end).
Push-Location $api
try { uv run python -m app.scenario.cli recette | Out-Host } finally { Pop-Location }

# 2. Captures, one scenario at a time.
$failed = @()
if (-not $SansCaptures -and $files.Count -gt 0) {
    New-Item -ItemType Directory -Force $captures | Out-Null
    Push-Location $web
    try {
        foreach ($f in $files) {
            $num = $f.Name.Substring(0, 2)
            Get-ChildItem $captures -Filter "recette-$num-*.png" -ErrorAction SilentlyContinue | Remove-Item -Force
            Write-Host "Captures $num ($($f.Name))"
            $env:RECETTE = $num
            npx playwright test e2e/recette.spec.ts --grep "recette $num" | Out-Host
            if ($LASTEXITCODE -ne 0) { $failed += $num }
        }
    } finally {
        Remove-Item Env:RECETTE -ErrorAction SilentlyContinue
        Pop-Location
    }
}

# 3. Report with the captures found.
Push-Location $api
try { uv run python -m app.scenario.cli recette | Out-Host } finally { Pop-Location }

if ($failed.Count -gt 0) { Write-Host "Captures failed for: $($failed -join ', ')" -ForegroundColor Yellow }
Write-Host "Report: docs\recette\RAPPORT.md ; captures: web\e2e\captures\recette\"
