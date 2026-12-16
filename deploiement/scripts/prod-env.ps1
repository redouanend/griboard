# Builds the production .env from the local .env that works (docs/DEPLOIEMENT.md, section 4).
# Run from the repo root on the PC:  powershell -ExecutionPolicy Bypass -File deploiement\scripts\prod-env.ps1
# (PowerShell names ignore case: the list is $result, never $out, which is $Out.)
# Writes $HOME\griboard-prod.env (outside the repo). Secrets are read from the local .env or typed
# here (hidden): nothing is printed but the names of the keys.
param(
    [string]$Source = ".env",
    [string]$Out = "$HOME\griboard-prod.env"
)
$ErrorActionPreference = "Stop"
if (-not (Test-Path $Source)) { throw "No $Source here: run from the root of the griboard repo." }

# Keys the image fixes itself, or that only make sense on the PC
$drop = @("DATABASE_URL", "DB_CREATE_ALL", "API_INTERNAL_URL", "DEV_ORIGINS", "VOIX_CACHE_DIR",
    "VIDEO_CACHE_DIR", "RECETTE_DIR", "VOIX_DIR", "LIEN_MEDIA_DIR", "ESSAI_REDEMARRAGE",
    "GOOGLE_FAKE_EMAIL", "GRIBOARD_VERSION")

# Production values (they replace the local ones)
$set = [ordered]@{
    "ENV"                   = "production"
    "PUBLIC_URL"            = "https://griboard.fr"
    "NEXT_PUBLIC_SITE_URL"  = "https://griboard.fr"
    "COOKIE_SECURE"         = "true"
    "IP_DEPUIS_PROXY"       = "true"
    "GOOGLE_OAUTH_PROVIDER" = "google"
    "EMAIL_PROVIDER"        = "resend"
    "EMAIL_FROM"            = "Griboard <no-reply@griboard.fr>"
    "STRIPE_PROVIDER"       = "stripe"
    "TEMPS_SANS_COMPTE_MIN" = "0"
    "PLAFOND_JOUR_USD"      = "20"
    "ALERTE_SEUIL"          = "20"
    "ALERTE_FENETRE_MIN"    = "10"
    "ALERTE_PAUSE_MIN"      = "60"
    "GRIBOARD_REGISTRY"     = "ghcr.io/redouanend"
    "GRIBOARD_BIND"         = "172.17.0.1"
    "GRIBOARD_API_PORT"     = "8100"
    "GRIBOARD_WEB_PORT"     = "3100"
}

$lines = Get-Content $Source -Encoding UTF8
$local = @{}
foreach ($l in $lines) {
    if ($l -match '^\s*([A-Z0-9_]+)\s*=(.*)$') { $local[$Matches[1]] = $Matches[2].Trim() }
}

function Ask([string]$name, [string]$why) {
    $s = Read-Host "$name ($why)" -AsSecureString
    $v = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))
    if (-not $v) { throw "$name is empty." }
    return $v.Trim()
}

# Postgres: a new password, letters and digits only (it goes into a URL)
$set["POSTGRES_PASSWORD"] = -join ((1..48) | ForEach-Object { '{0:x}' -f (Get-Random -Maximum 16) })

# The webhook secret of the Dashboard endpoint (not the one of `stripe listen`)
$set["STRIPE_WEBHOOK_SECRET"] = Ask "STRIPE_WEBHOOK_SECRET" "whsec_ of the Stripe endpoint griboard-prod-test, eye icon"

foreach ($k in @("STRIPE_SECRET_KEY", "GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "RESEND_API_KEY", "ANTHROPIC_API_KEY")) {
    if (-not $local[$k]) { $set[$k] = Ask $k "missing in the local .env" }
}
if (-not $local["ADMIN_EMAILS"]) { $set["ADMIN_EMAILS"] = (Read-Host "ADMIN_EMAILS (your e-mail)").Trim() }

$result = New-Object System.Collections.Generic.List[string]
foreach ($l in $lines) {
    if ($l -match '^\s*([A-Z0-9_]+)\s*=') {
        $k = $Matches[1]
        if ($drop -contains $k -or $set.Contains($k)) { continue }
    }
    $result.Add($l)
}
$result.Add("")
$result.Add("# --- production (deploiement/scripts/prod-env.ps1) ---")
foreach ($k in $set.Keys) { $result.Add("$k=$($set[$k])") }

# UTF-8 without BOM, LF line ends (read by docker compose on Linux)
[IO.File]::WriteAllText($Out, (($result -join "`n") + "`n"), (New-Object Text.UTF8Encoding $false))
Write-Host "Written: $Out ($($result.Count) lines). Keys set for production: $($set.Keys -join ', ')"
Write-Host "Next: scp `"$Out`" carrieretudes-vps:/srv/griboard/.env"
