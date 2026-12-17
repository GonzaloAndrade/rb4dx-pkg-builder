[CmdletBinding()]
param(
    [string]$Base,
    [string]$Update,
    [string]$Deluxe,
    [string]$Packager,
    [string]$Distro = 'Ubuntu',
    [switch]$CheckOnly,
    [switch]$CompileOnly,
    [switch]$SkipSystemPackages
)
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$projectRoot = $PSScriptRoot
if ($Base) { $Base = [System.IO.Path]::GetFullPath($Base) }
if ($Update) { $Update = [System.IO.Path]::GetFullPath($Update) }
if ($Deluxe) { $Deluxe = [System.IO.Path]::GetFullPath($Deluxe) }
if ($Packager) { $Packager = [System.IO.Path]::GetFullPath($Packager) }
Set-Location -LiteralPath $projectRoot
$venvPython = '.\.venv\Scripts\python.exe'
if (-not $CheckOnly -and -not (Test-Path -LiteralPath $venvPython)) {
    & .\install.ps1 -Distro $Distro -SkipSystemPackages:$SkipSystemPackages
    $SkipSystemPackages = $true
}
$builderArguments = @((Join-Path $projectRoot 'builder.py'))
if ($CheckOnly) { $builderArguments += 'check' } else { $builderArguments += 'build' }
foreach ($entry in @(@('--base', $Base), @('--update', $Update), @('--deluxe', $Deluxe), @('--packager', $Packager))) {
    if ($entry[1]) { $builderArguments += @($entry[0], $entry[1]) }
}
$builderArguments += @('--distro', $Distro)
if ($CompileOnly) { $builderArguments += '--compile-only' }
if ($SkipSystemPackages) { $builderArguments += '--skip-system-packages' }
if ($CheckOnly -and -not (Test-Path -LiteralPath $venvPython)) {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3 @builderArguments
    } elseif (Get-Command python -ErrorAction SilentlyContinue) {
        & python @builderArguments
    } else { throw 'Instala Python 3.11 o posterior para comprobar los archivos.' }
} else {
    & $venvPython @builderArguments
}
if ($LASTEXITCODE -ne 0) { throw 'El generador se detuvo. Tus archivos originales no se han modificado.' }
