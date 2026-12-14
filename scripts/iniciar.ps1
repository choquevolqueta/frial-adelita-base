<#
.SYNOPSIS
    Crea el entorno virtual, instala dependencias y levanta la API de Frial Adelita.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts/iniciar.ps1

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts/iniciar.ps1 -Indexar

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts/iniciar.ps1 -Reinstalar -Indexar
#>
param(
    [switch]$Reinstalar,
    [switch]$Indexar,
    [switch]$SoloEntorno,
    [int]$Puerto = 8000
)

$ErrorActionPreference = "Stop"
$Raiz = Split-Path -Parent $PSScriptRoot
Push-Location $Raiz

try {
    $candidatos = @(
        @{ Exe = "py"; Args = @("-3.13") },
        @{ Exe = "py"; Args = @("-3") },
        @{ Exe = "python3.13"; Args = @() },
        @{ Exe = "python3"; Args = @() },
        @{ Exe = "python"; Args = @() }
    )

    $python = $null
    foreach ($candidato in $candidatos) {
        try {
            $prueba = @(
                $candidato.Args +
                @("-c", "import sys; sys.exit(0 if sys.version_info >= (3,13) else 1)")
            )
            & $candidato.Exe @prueba 2>$null
            if ($LASTEXITCODE -eq 0) {
                $python = $candidato
                break
            }
        }
        catch {
            # Probamos el siguiente candidato.
        }
    }

    if ($null -eq $python) {
        throw "No se encontró Python 3.13 o superior. Instalalo desde https://www.python.org/downloads/ y volvé a ejecutar este script."
    }

    $Venv = Join-Path $Raiz "venv"
    $VenvPython = Join-Path $Venv "Scripts\python.exe"

    if ($Reinstalar -and (Test-Path $Venv)) {
        Remove-Item -Recurse -Force $Venv
    }

    if (-not (Test-Path $VenvPython)) {
        Write-Host "Creando entorno virtual con $($python.Exe) $($python.Args -join ' ')..."
        & $python.Exe @($python.Args + @("-m", "venv", $Venv))
    }

    Write-Host "Instalando dependencias..."
    & $VenvPython -m pip install --upgrade pip
    & $VenvPython -m pip install -r (Join-Path $Raiz "requirements.txt")

    $envPath = Join-Path $Raiz ".env"
    if (-not (Test-Path $envPath)) {
        Copy-Item (Join-Path $Raiz ".env.example") $envPath
        Write-Warning "Se creó .env. Completá GOOGLE_API_KEY antes de indexar o consultar."
    }

    Write-Host "Entorno listo: $VenvPython"

    if ($Indexar) {
        & $VenvPython -m src.rag_indexer
    }

    if ($SoloEntorno) {
        return
    }

    if (-not (Test-Path (Join-Path $Raiz "chroma_db"))) {
        Write-Warning "No existe chroma_db. Ejecutá: powershell -ExecutionPolicy Bypass -File scripts/iniciar.ps1 -Indexar"
    }

    Write-Host "Levantando API en http://127.0.0.1:$Puerto ..."
    & $VenvPython -m uvicorn api.main:app --port $Puerto
}
finally {
    Pop-Location
}
