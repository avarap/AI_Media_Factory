# Run from a clone on Atlantis. Read-only; no installation or credential prompts.
$ErrorActionPreference = 'Stop'
$failed = $false
Write-Host '=== ATLANTIS GPU ==='
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
    & nvidia-smi '--query-gpu=name,driver_version,memory.total,memory.used,temperature.gpu,power.limit,utilization.gpu' '--format=csv'
    if ($LASTEXITCODE -ne 0) { $failed = $true }
} else { Write-Warning 'nvidia-smi not found'; $failed = $true }
Write-Host '=== GIT ==='
if (Get-Command git -ErrorAction SilentlyContinue) {
    & git --version
    if ($LASTEXITCODE -ne 0) { $failed = $true }
} else { Write-Warning 'git not found'; $failed = $true }
if (-not (Get-Command ssh -ErrorAction SilentlyContinue)) { throw 'OpenSSH client not found' }
Write-Host '=== HP SSH ==='
& ssh -o BatchMode=yes -o ConnectTimeout=8 hp hostname
if ($LASTEXITCODE -ne 0) { $failed = $true }
Write-Host '=== GEEKOM PREFLIGHT ==='
$scriptPath = Join-Path $PSScriptRoot 'preflight-geekom.sh'
# Strip CR characters on the remote side so Windows checkout line endings work.
Get-Content -Raw -LiteralPath $scriptPath | & ssh -o BatchMode=yes -o ConnectTimeout=8 geekom "tr -d '\r' | bash -s"
if ($LASTEXITCODE -ne 0) { $failed = $true }
if ($failed) { Write-Warning 'One or more checks failed. Review output.'; exit 1 }
