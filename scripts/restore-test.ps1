param(
    [switch]$KeepEnvironment,
    [int]$ValidateLimit = 25
)

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$postgresRoot = Join-Path $repoRoot "backups/postgres"
$minioRoot = Join-Path $repoRoot "backups/minio"

if (-not (Test-Path $postgresRoot)) {
    throw "Backup PostgreSQL nao encontrado em $postgresRoot"
}
if (-not (Test-Path $minioRoot)) {
    throw "Backup MinIO nao encontrado em $minioRoot"
}

$postgresSnapshot = Get-ChildItem -Path $postgresRoot -Directory |
    Sort-Object Name -Descending |
    Where-Object {
        $dump = Join-Path $_.FullName "atestoaero.dump"
        (Test-Path $dump) -and ((Get-Item $dump).Length -gt 1024)
    } |
    Select-Object -First 1

$minioSnapshot = Get-ChildItem -Path $minioRoot -Directory |
    Sort-Object Name -Descending |
    Where-Object {
        $bucket = Join-Path $_.FullName "atestoaero"
        (Test-Path $bucket) -and ((Get-ChildItem $bucket -Recurse -File | Measure-Object).Count -gt 0)
    } |
    Select-Object -First 1

if (-not $postgresSnapshot) {
    throw "Nenhum snapshot PostgreSQL encontrado."
}
if (-not $minioSnapshot) {
    throw "Nenhum snapshot MinIO encontrado."
}

$dumpPath = "/backups/postgres/$($postgresSnapshot.Name)/atestoaero.dump"
$minioPath = "/backups/minio/$($minioSnapshot.Name)/atestoaero"

Write-Host "AtestoAero restore-test"
Write-Host "PostgreSQL snapshot: $($postgresSnapshot.Name)"
Write-Host "MinIO snapshot:      $($minioSnapshot.Name)"
Write-Host ""

Push-Location $repoRoot
try {
    $env:RESTORE_DUMP = $dumpPath
    $env:RESTORE_SOURCE = $minioPath
    $env:RESTORE_VALIDATE_LIMIT = "$ValidateLimit"

    function Invoke-RestoreCompose {
        param([string[]]$ComposeArgs)
        $baseArgs = @("compose", "-p", "atestoaero_restore_test", "-f", "docker-compose.restore-test.yml")
        & docker @baseArgs @ComposeArgs
        if ($LASTEXITCODE -ne 0) {
            throw "docker compose restore-test falhou: $($ComposeArgs -join ' ')"
        }
    }

    Invoke-RestoreCompose @("down", "-v", "--remove-orphans")
    Invoke-RestoreCompose @("up", "-d", "restore-db", "restore-minio", "restore-minio-init")
    Invoke-RestoreCompose @("run", "--rm", "restore-postgres")
    Invoke-RestoreCompose @("run", "--rm", "restore-minio-data")
    Invoke-RestoreCompose @("run", "--rm", "restore-verify")

    Write-Host ""
    Write-Host "Restore-test concluido com sucesso."
}
finally {
    if (-not $KeepEnvironment) {
        docker compose -p atestoaero_restore_test -f docker-compose.restore-test.yml down -v --remove-orphans
    }
    Pop-Location
    Remove-Item Env:\RESTORE_DUMP -ErrorAction SilentlyContinue
    Remove-Item Env:\RESTORE_SOURCE -ErrorAction SilentlyContinue
    Remove-Item Env:\RESTORE_VALIDATE_LIMIT -ErrorAction SilentlyContinue
}
