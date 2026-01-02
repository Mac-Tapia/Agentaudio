# Script de inicio rápido para Docker
# Construye la imagen y ejecuta un test

Write-Host "🐳 Configuración de Docker para Agentaudio" -ForegroundColor Cyan
Write-Host ""

# Verificar Docker instalado
try {
    docker --version | Out-Null
    Write-Host "✅ Docker instalado" -ForegroundColor Green
} catch {
    Write-Host "❌ Docker no encontrado. Instala Docker Desktop:" -ForegroundColor Red
    Write-Host "   https://www.docker.com/products/docker-desktop/" -ForegroundColor Yellow
    exit 1
}

# Verificar docker-compose
try {
    docker-compose --version | Out-Null
    Write-Host "✅ Docker Compose instalado" -ForegroundColor Green
} catch {
    Write-Host "❌ Docker Compose no encontrado" -ForegroundColor Red
    exit 1
}

# Verificar .env
if (Test-Path ".env") {
    Write-Host "✅ Archivo .env encontrado" -ForegroundColor Green
} else {
    Write-Host "⚠️  Archivo .env no encontrado" -ForegroundColor Yellow
    Write-Host "   Creando .env de ejemplo..."
    
    @"
# API Keys
OPENAI_API_KEY=sk-your-key-here
HUGGINGFACE_TOKEN=hf_your-token-here

# LLM Configuration
OPENAI_BASE_URL=http://host.docker.internal:1234/v1
GPT_MODEL=gpt-4

# Whisper Configuration
WHISPER_MODEL=medium
"@ | Out-File -FilePath ".env" -Encoding utf8
    
    Write-Host "✅ Archivo .env creado. Edítalo con tus API keys" -ForegroundColor Green
}

Write-Host ""
Write-Host "📋 Siguiente paso: Construir imagen Docker" -ForegroundColor Cyan
Write-Host ""
Write-Host "Opciones:" -ForegroundColor White
Write-Host "  1. Script automatizado:  .\docker-run.ps1 build" -ForegroundColor Yellow
Write-Host "  2. Manual:              docker-compose build" -ForegroundColor Yellow
Write-Host ""
Write-Host "Después de construir:" -ForegroundColor White
Write-Host "  .\docker-run.ps1 shell   # Abrir shell interactivo" -ForegroundColor Yellow
Write-Host "  .\docker-run.ps1 test    # Ejecutar tests" -ForegroundColor Yellow
Write-Host "  .\docker-run.ps1 jupyter # Iniciar Jupyter" -ForegroundColor Yellow
Write-Host ""

$response = Read-Host "¿Construir imagen ahora? (s/n)"
if ($response -eq 's' -or $response -eq 'S' -or $response -eq 'y' -or $response -eq 'Y') {
    Write-Host ""
    Write-Host "🔨 Construyendo imagen Docker (esto tomará varios minutos)..." -ForegroundColor Cyan
    docker-compose build agentaudio
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host ""
        Write-Host "✅ Imagen construida exitosamente!" -ForegroundColor Green
        Write-Host ""
        Write-Host "🚀 Para iniciar:" -ForegroundColor Cyan
        Write-Host "   .\docker-run.ps1 shell" -ForegroundColor Yellow
    } else {
        Write-Host ""
        Write-Host "❌ Error construyendo imagen" -ForegroundColor Red
        exit 1
    }
}
