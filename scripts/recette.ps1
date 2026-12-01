# Acceptance run of the scenario prompt (S07), see docs/recette/README.md.
#   .\scripts\recette.ps1                 # every docs/recette/scenarios/NN-*.json
#   .\scripts\recette.ps1 -Numeros 1,5    # only some statements
#   .\scripts\recette.ps1 -SansCaptures   # validation and report only
#   .\scripts\recette.ps1 -Dossier docs\recette\comparaison\haiku   # scenarios of one model (S08b)
# 1. validates the scenarios (quick summary), 2. takes 3 captures per scenario with Playwright
# (answer bar closed, except during a question, as the student sees it),
# one scenario at a time (limited memory), 3. writes the report.
# A scenario in "cahier" layout (S08e): the 3 captures are the camera's view, plus the whole
# notebook at the end (recette-NN-plein.png).
# A folder of `comparer --fil` (fil.json next to the lessons, S08m): each lesson is served with
# fil.sans_solution and laid out like the player showed it (no holes).
# With -Dossier: the API serves that folder (RECETTE_DIR), the captures go to
# web\e2e\captures\<folder name>, and the report is <folder>\RAPPORT.md (validation, captures and
# generation figures, `cli rapport`).
param(
    [int[]]$Numeros = @(),
    [switch]$SansCaptures,
    [string]$Dossier = ""
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$api = Join-Path $root "api"
$web = Join-Path $root "web"
$scenarios = Join-Path $root "docs\recette\scenarios"
$captures = Join-Path $web "e2e\captures\recette"
$capturesRel = "e2e/captures/recette"

if ($Dossier -ne "") {
    $scenarios = (Resolve-Path $Dossier).Path
    $name = Split-Path -Leaf $scenarios
    $captures = Join-Path $web "e2e\captures\$name"
    $capturesRel = "e2e/captures/$name"
    $env:RECETTE_DIR = $scenarios
    $env:RECETTE_CAPTURES = $capturesRel
    try {
        Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 2 | Out-Null
        Write-Host "An API already runs on port 8000: stop it, so that Playwright starts one serving $scenarios" -ForegroundColor Yellow
        exit 1
    } catch { }
}

function Write-Report {
    Push-Location $api
    try {
        if ($Dossier -ne "") { uv run python -m app.scenario.cli rapport --dossier $scenarios | Out-Host }
        else { uv run python -m app.scenario.cli recette | Out-Host }
    } finally { Pop-Location }
}

$files = @()
if (Test-Path $scenarios) {
    $files = Get-ChildItem $scenarios -Filter "*.json" | Where-Object { $_.Name -match '^\d{2}-' } | Sort-Object Name
}
if ($Numeros.Count -gt 0) {
    $files = $files | Where-Object { $Numeros -contains [int]$_.Name.Substring(0, 2) }
}
Write-Host "Scenarios: $($files.Count) ($scenarios)"

try {
    # 1. Validation (also rewritten in the report at the end).
    Write-Report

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
    Write-Report
} finally {
    Remove-Item Env:RECETTE_DIR -ErrorAction SilentlyContinue
    Remove-Item Env:RECETTE_CAPTURES -ErrorAction SilentlyContinue
}

if ($failed.Count -gt 0) { Write-Host "Captures failed for: $($failed -join ', ')" -ForegroundColor Yellow }
if ($Dossier -ne "") { Write-Host "Report: $scenarios\RAPPORT.md ; captures: web\$($capturesRel -replace '/', '\')\" }
else { Write-Host "Report: docs\recette\RAPPORT.md ; captures: web\e2e\captures\recette\" }
