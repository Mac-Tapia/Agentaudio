# Script de PowerShell para ejecutar Agentaudio en Docker
# Uso: .\docker-run.ps1 [build|start|stop|logs|shell|test|jupyter]

param(
    [Parameter(Position=0)]
    [ValidateSet('build','start','stop','logs','shell','test','jupyter','gpu-test')]
    [string]$Command = 'build'
)

$ErrorActionPreference = "Stop"

function Show-Usage {
    Write-Host @"
🎤 Agentaudio - Docker Management Script

Uso: .\docker-run.ps1 <comando>

Comandos disponibles:
  build      Construir imagen Docker
  start      Iniciar contenedor en background
  stop       Detener contenedor
  logs       Ver logs del contenedor
  shell      Abrir shell interactivo en el contenedor
  test       Ejecutar tests del sistema
  gpu-test   Verificar disponibilidad de GPU
  jupyter    Iniciar Jupyter Notebook (puerto 8889)

Ejemplos:
  .\docker-run.ps1 build
  .\docker-run.ps1 start
  .\docker-run.ps1 shell
  .\docker-run.ps1 test

"@
}

function Check-DockerGPU {
    Write-Host "🔍 Verificando soporte de GPU..."
    try {
        $gpuInfo = docker run --rm --gpus all nvidia/cuda:12.1.0-base-ubuntu22.04 nvidia-smi 2>&1
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✅ GPU disponible en Docker" -ForegroundColor Green
            return $true
        } else {
            Write-Host "⚠️  GPU no disponible. Instala NVIDIA Container Toolkit:" -ForegroundColor Yellow
            Write-Host "   https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html"
            return $false
        }
    } catch {
        Write-Host "❌ Error verificando GPU: $_" -ForegroundColor Red
        return $false
    }
}

function Build-Image {
    Write-Host "🔨 Construyendo imagen Docker..."
    docker-compose build agentaudio
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ Imagen construida exitosamente" -ForegroundColor Green
    } else {
        Write-Host "❌ Error construyendo imagen" -ForegroundColor Red
        exit 1
    }
}

function Start-Container {
    Write-Host "🚀 Iniciando contenedor..."
    docker-compose up -d agentaudio
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ Contenedor iniciado" -ForegroundColor Green
        Write-Host "💡 Usa '.\docker-run.ps1 shell' para acceder"
    } else {
        Write-Host "❌ Error iniciando contenedor" -ForegroundColor Red
        exit 1
    }
}

function Stop-Container {
    Write-Host "🛑 Deteniendo contenedor..."
    docker-compose down
    Write-Host "✅ Contenedor detenido" -ForegroundColor Green
}

function Show-Logs {
    Write-Host "📋 Mostrando logs..."
    docker-compose logs -f agentaudio
}

function Open-Shell {
    Write-Host "🐚 Abriendo shell interactivo..."
    docker-compose exec agentaudio /bin/bash
}

function Run-Tests {
    Write-Host "🧪 Ejecutando tests del sistema..."
    docker-compose exec agentaudio python test_system.py
}

function Test-GPU {
    Write-Host "🎮 Verificando GPU en contenedor..."
    docker-compose exec agentaudio python -c @"
import torch
print(f'PyTorch: {torch.__version__}')
print(f'CUDA disponible: {torch.cuda.is_available()}')
if torch.cuda.is_available():
    print(f'GPU: {torch.cuda.get_device_name(0)}')
    print(f'Memoria GPU: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.2f} GB')
"@
}

function Start-Jupyter {
    Write-Host "📓 Iniciando Jupyter Notebook..."
    docker-compose up -d jupyter
    Start-Sleep -Seconds 2
    Write-Host "✅ Jupyter disponible en: http://localhost:8889" -ForegroundColor Green
    Write-Host "💡 Sin contraseña configurada"
}

# Ejecución principal
Write-Host "🎤 Agentaudio Docker Manager" -ForegroundColor Cyan
Write-Host ""

switch ($Command) {
    'build' {
        Check-DockerGPU
        Build-Image
    }
    'start' {
        Start-Container
    }
    'stop' {
        Stop-Container
    }
    'logs' {
        Show-Logs
    }
    'shell' {
        Open-Shell
    }
    'test' {
        Run-Tests
    }
    'gpu-test' {
        Test-GPU
    }
    'jupyter' {
        Start-Jupyter
    }
    default {
        Show-Usage
    }
}
