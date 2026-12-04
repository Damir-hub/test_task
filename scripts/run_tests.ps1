<#
.SYNOPSIS
    Запуск тестов и генерация Allure-отчёта.
.DESCRIPTION
    По умолчанию запускает весь набор. Ключ -StrictBugs запускает только
    тесты известных дефектов без xfail, чтобы увидеть реальные падения.
#>
param(
    [switch]$StrictBugs,
    [switch]$SkipReport,
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$ExtraArgs
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$python = "python"
if (Test-Path ".venv\Scripts\python.exe") {
    $python = ".venv\Scripts\python.exe"
}

$pytestArgs = @("-m", "pytest")
if ($StrictBugs) {
    $pytestArgs += @(
        "--runxfail", "-m", "bug",
        "--alluredir=allure-results-bugs", "--clean-alluredir"
    )
}
if ($ExtraArgs) {
    $pytestArgs += $ExtraArgs
}

Write-Host "Python: $python" -ForegroundColor Cyan
Write-Host "pytest $($pytestArgs -join ' ')" -ForegroundColor Cyan
& $python @pytestArgs
$code = $LASTEXITCODE

if (-not $SkipReport) {
    if ($StrictBugs) {
        & (Join-Path $PSScriptRoot "generate_report.ps1") `
            -Results "allure-results-bugs" -Report "allure-report-bugs"
    } else {
        & (Join-Path $PSScriptRoot "generate_report.ps1")
    }
}

exit $code
