param(
    [string]$R42Archive = "$HOME\Downloads\r4.2.tar.bz2",
    [string]$AnswersArchive = "$HOME\Downloads\answers.tar.bz2",
    [switch]$SkipHttp
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "=== Step 1: Checking downloaded CMU CERT r4.2 archives ===" -ForegroundColor Cyan
if (-not (Test-Path $R42Archive)) {
    Write-Error "Could not find $R42Archive. Please download r4.2.tar.bz2 from https://doi.org/10.1184/R1/12841247.v1 first."
}
if (-not (Test-Path $AnswersArchive)) {
    Write-Error "Could not find $AnswersArchive. Please download answers.tar.bz2 from https://doi.org/10.1184/R1/12841247.v1 first."
}

New-Item -ItemType Directory -Force -Path "data\answers" | Out-Null
New-Item -ItemType Directory -Force -Path "data" | Out-Null

Write-Host "=== Step 2: Extracting answers.tar.bz2 ===" -ForegroundColor Cyan
tar.exe -xjf $AnswersArchive -C "data\answers"

Write-Host "=== Step 3: Extracting r4.2.tar.bz2 (this takes a few minutes for ~15 GB) ===" -ForegroundColor Cyan
if ($SkipHttp) {
    Write-Host "  (Skipping 14 GB http.csv via -SkipHttp mode)" -ForegroundColor Yellow
    tar.exe -xjf $R42Archive --exclude="*http.csv" -C "data"
} else {
    tar.exe -xjf $R42Archive -C "data"
}

Write-Host "=== Step 4: Building real CERT r4.2 user-day + 14-day rolling deviation features ===" -ForegroundColor Cyan
& ".\.venv\Scripts\python.exe" -m flmaids.preprocess --raw "data\r4.2" --answers "data\answers" --out "data\features_r42_real.csv.gz"

Write-Host "=== Step 5: Running FLMAIDS Federated XGBoost + AEE Benchmark ===" -ForegroundColor Cyan
& ".\.venv\Scripts\python.exe" -m flmaids.run_experiments --features "data\features_r42_real.csv.gz" --partition org

Write-Host "`n[DONE] Real CMU CERT r4.2 results and plots saved in: $PSScriptRoot\results_real_r42" -ForegroundColor Green
