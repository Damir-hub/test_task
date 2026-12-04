<#
.SYNOPSIS
    Генерирует HTML Allure-отчёт из allure-results.
.DESCRIPTION
    Ищет Allure CLI в PATH или в tools\allure, Java — в PATH или в tools\jre.
    Каталог временных файлов Java переносится в проект, чтобы отчёт собирался
    и в средах с ограниченным доступом к %TEMP%.
#>
param(
    [string]$Results = "allure-results",
    [string]$Report = "allure-report"
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Test-Path $Results)) {
    throw "Каталог результатов не найден: $Results. Сначала запустите pytest."
}

$allureCommand = Get-Command allure -ErrorAction SilentlyContinue
if ($allureCommand) {
    $allure = $allureCommand.Source
} else {
    $allure = Get-ChildItem "tools\allure" -Recurse -Filter "allure.bat" -ErrorAction SilentlyContinue |
        Select-Object -First 1 -ExpandProperty FullName
}

if (-not $allure) {
    throw "Allure CLI не найден. Установите Allure 2.x или распакуйте его в tools\allure."
}

$javaCommand = Get-Command java -ErrorAction SilentlyContinue
if ($javaCommand) {
    $java = $javaCommand.Source
} else {
    $java = Get-ChildItem "tools\jre" -Recurse -Filter "java.exe" -ErrorAction SilentlyContinue |
        Select-Object -First 1 -ExpandProperty FullName
}

if (-not $java) {
    throw "Java не найдена. Установите JRE 17+ или распакуйте JRE в tools\jre."
}

$env:JAVA_HOME = Split-Path (Split-Path $java -Parent) -Parent
$tmp = Join-Path $root ".tmp"
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
$env:ALLURE_OPTS = "-Djava.io.tmpdir=$tmp"

Write-Host "Allure: $allure" -ForegroundColor Cyan
Write-Host "Java:   $java" -ForegroundColor Cyan
& $allure generate $Results -o $Report --clean

if (-not (Test-Path (Join-Path $Report "index.html"))) {
    throw "Allure-отчёт не сформирован: $Report\index.html отсутствует."
}

Write-Host "Отчёт: $(Join-Path (Resolve-Path $root) $Report)\index.html" -ForegroundColor Green
