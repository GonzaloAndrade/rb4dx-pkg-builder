[CmdletBinding()]
param(
    [string]$Distro = 'Ubuntu',
    [switch]$SkipSystemPackages
)
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$projectRoot = $PSScriptRoot
Set-Location -LiteralPath $projectRoot
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw 'Instala Git para Windows y vuelve a abrir PowerShell.'
}
if (-not (Get-Command wsl -ErrorAction SilentlyContinue)) {
    throw 'Instala Ubuntu WSL primero. Consulta el README; Windows puede requerir un reinicio.'
}
$launcher = Get-Command py -ErrorAction SilentlyContinue
if ($launcher) {
    & $launcher.Source -3 -c 'import sys; assert sys.version_info >= (3,11), "Se requiere Python 3.11+"'
    if ($LASTEXITCODE -ne 0) { throw 'Se requiere Python 3.11 o posterior.' }
    if (-not (Test-Path -LiteralPath (Join-Path $projectRoot '.venv/Scripts/python.exe'))) {
        & $launcher.Source -3 -m venv (Join-Path $projectRoot '.venv')
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el entorno Python.' }
    }
} else {
    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if (-not $pythonCommand) { throw 'Instala Python 3.11 o posterior y vuelve a abrir PowerShell.' }
    & $pythonCommand.Source -c 'import sys; assert sys.version_info >= (3,11), "Se requiere Python 3.11+"'
    if ($LASTEXITCODE -ne 0) { throw 'Se requiere Python 3.11 o posterior.' }
    if (-not (Test-Path -LiteralPath (Join-Path $projectRoot '.venv/Scripts/python.exe'))) {
        & $pythonCommand.Source -m venv (Join-Path $projectRoot '.venv')
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el entorno Python.' }
    }
}
$venvPython = '.\.venv\Scripts\python.exe'
& $venvPython -m pip install --disable-pip-version-check -r (Join-Path $projectRoot 'requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'No se pudieron instalar las dependencias de Python.' }
$setupArguments = @((Join-Path $projectRoot 'builder.py'), 'setup', '--distro', $Distro)
if ($SkipSystemPackages) { $setupArguments += '--skip-system-packages' }
& $venvPython @setupArguments
if ($LASTEXITCODE -ne 0) { throw 'La preparación de herramientas falló. Revisa el mensaje anterior.' }
