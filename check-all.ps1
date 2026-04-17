param(
    [string]$ApiUrl = "http://127.0.0.1:8000/health",
    [string]$ServiceName = "smarthome-api"
)

$ErrorActionPreference = "Stop"
$failedChecks = 0

function Run-Check {
    param(
        [string]$Name,
        [scriptblock]$Action
    )

    try {
        & $Action
        Write-Host "[PASS] $Name" -ForegroundColor Green
    }
    catch {
        $script:failedChecks += 1
        Write-Host "[FAIL] $Name" -ForegroundColor Red
        Write-Host "        $($_.Exception.Message)" -ForegroundColor DarkRed
    }
}

Write-Host "SmartHome Check-All" -ForegroundColor Cyan
Write-Host "Project: $PWD" -ForegroundColor Cyan

Run-Check -Name "Docker daemon available" -Action {
    $out = docker version --format "{{.Server.Version}}" 2>$null
    if (-not $out) {
        throw "Docker server indisponible. Demarre Docker Desktop."
    }
}

Run-Check -Name "Compose service running" -Action {
    $json = docker compose ps --format json
    if (-not $json) {
        throw "Aucun service trouve avec docker compose ps."
    }

    $services = $json | ConvertFrom-Json
    if ($services -isnot [System.Array]) {
        $services = @($services)
    }

    $target = $services | Where-Object { $_.Service -eq $ServiceName -or $_.Name -eq $ServiceName -or $_.Name -like "*$ServiceName*" }
    if (-not $target) {
        throw "Service '$ServiceName' non trouve."
    }

    $running = $target | Where-Object { $_.State -eq "running" }
    if (-not $running) {
        throw "Service '$ServiceName' trouve mais non running."
    }
}

Run-Check -Name "API health endpoint" -Action {
    $resp = Invoke-RestMethod -Uri $ApiUrl -Method Get
    if (-not $resp.status) {
        throw "Reponse health sans champ 'status'."
    }
    if ($resp.status -ne "ok") {
        throw "API status attendu 'ok', recu '$($resp.status)'."
    }
}

Run-Check -Name "OpenAPI docs reachable" -Action {
    $resp = Invoke-WebRequest -Uri ($ApiUrl -replace "/health$", "/docs") -UseBasicParsing
    if ($resp.StatusCode -ne 200) {
        throw "Docs non accessibles (HTTP $($resp.StatusCode))."
    }
}

Run-Check -Name "Recent container logs accessible" -Action {
    $logs = docker compose logs --tail 10 $ServiceName 2>$null
    if (-not $logs) {
        throw "Impossible de lire les logs du service '$ServiceName'."
    }
}

if ($failedChecks -eq 0) {
    Write-Host "" 
    Write-Host "VERDICT FINAL: PASS" -ForegroundColor Green
    exit 0
}

Write-Host ""
Write-Host "VERDICT FINAL: FAIL ($failedChecks check(s) en echec)" -ForegroundColor Red
exit 1
