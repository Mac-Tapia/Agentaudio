# 🎤 Agentaudio - Guía de Despliegue Completa

## 📊 Comparativa: Local vs Docker

| Característica | Ambiente Local | Docker |
|---------------|----------------|---------|
| **Instalación** | Manual, dependencias del sistema | Automatizada, self-contained |
| **Portabilidad** | Requiere Python 3.11, CUDA, ffmpeg | Solo Docker + GPU drivers |
| **Reproducibilidad** | Varía por sistema | Consistente entre ambientes |
| **Performance GPU** | Nativa | ~95% de rendimiento nativo |
| **Actualizaciones** | pip install | Reconstruir imagen |
| **Desarrollo** | Más rápido (sin rebuild) | Más lento (con rebuild) |
| **Producción** | Riesgos de dependencias | Recomendado ✅ |

**Recomendación**: 
- **Desarrollo**: Ambiente local (`venv/`)
- **Producción/Deployment**: Docker

---

## 🚀 Opción 1: Ambiente Local (Ya configurado)

### Estado Actual
✅ Python 3.11 con venv  
✅ PyTorch 2.9.1+cu126 con CUDA  
✅ RTX 4060 GPU detectada  
✅ Todas las dependencias instaladas  
✅ Tests funcionando  

### Uso Diario
```powershell
# Activar ambiente
.\venv\Scripts\Activate.ps1

# Ejecutar transcripción
python test_transcription.py

# Ejecutar análisis de calidad
python test_quality_analysis.py

# Pipeline completo
python test_full_system.py

# Notebook interactivo
jupyter notebook analisis_audios_mejorado.ipynb
```

### Actualizar Dependencias
```powershell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt --upgrade
```

---

## 🐳 Opción 2: Docker (Nuevo - Para producción)

### Requisitos Previos

#### 1. Docker Desktop (Windows)
```powershell
# Descargar: https://www.docker.com/products/docker-desktop/
# Instalar y reiniciar PC
# Verificar:
docker --version
docker-compose --version
```

#### 2. NVIDIA Container Toolkit (GPU Support)
Solo si quieres usar GPU en Docker:

**En WSL2 (Ubuntu):**
```bash
# Abrir WSL2
wsl

# Instalar toolkit
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
curl -s -L https://nvidia.github.io/libnvidia-container/$distribution/libnvidia-container.list | \
  sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
  sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list

sudo apt-get update
sudo apt-get install -y nvidia-container-toolkit
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker

# Verificar
docker run --rm --gpus all nvidia/cuda:12.1.0-base-ubuntu22.04 nvidia-smi
```

### Setup Inicial

```powershell
# 1. Ejecutar script de configuración
.\docker-setup.ps1

# O manualmente:
# 2. Construir imagen (primera vez, ~10-15 min)
.\docker-run.ps1 build

# 3. Verificar GPU
.\docker-run.ps1 gpu-test
```

### Uso Docker

#### Shell Interactivo
```powershell
# Iniciar contenedor y abrir shell
.\docker-run.ps1 shell

# Dentro del contenedor:
python test_transcription.py
python test_quality_analysis.py
exit
```

#### Ejecución Directa
```powershell
# Ejecutar tests desde PowerShell
.\docker-run.ps1 test

# Ver logs
.\docker-run.ps1 logs
```

#### Jupyter Notebook
```powershell
# Iniciar Jupyter en puerto 8889
.\docker-run.ps1 jupyter

# Abrir navegador: http://localhost:8889
# Abrir: analisis_audios_mejorado.ipynb
```

#### Procesamiento de Audios
```powershell
# Copiar audios a ./data/audios/MOVIL/
# Iniciar shell
.\docker-run.ps1 shell

# Dentro del contenedor:
python -c "
from agents.transcription_agent import TranscriptionAgent
import config

agent = TranscriptionAgent(whisper_model='medium', use_gpu=True)
results = agent.process_directory(
    audio_dir=config.AUDIO_DIR,
    output_dir=config.TRANSCRIPTION_DIR
)
print(f'Procesados: {len(results)} audios')
"

# Resultados en ./output/transcriptions/
```

---

## 🔄 Workflows Recomendados

### Desarrollo (Local)
```powershell
# 1. Activar venv
.\venv\Scripts\Activate.ps1

# 2. Editar código con VS Code
code .

# 3. Probar cambios
python test_transcription.py

# 4. Ejecutar notebooks
jupyter notebook analisis_audios_mejorado.ipynb

# 5. Commit cambios
git add .
git commit -m "Feature: ..."
```

### Testing (Docker)
```powershell
# 1. Construir imagen con cambios
.\docker-run.ps1 build

# 2. Ejecutar tests
.\docker-run.ps1 test

# 3. Verificar resultados
.\docker-run.ps1 shell
ls output/transcriptions/
exit
```

### Producción (Docker)
```powershell
# 1. Preparar datos
# Copiar audios a ./data/audios/MOVIL/

# 2. Ejecutar procesamiento en background
docker-compose up -d agentaudio

# 3. Monitorear progreso
docker-compose logs -f agentaudio

# 4. Detener cuando termine
docker-compose down
```

---

## 📊 Benchmarks de Performance

### Transcripción con Whisper (Audio de 5 minutos)

| Configuración | Tiempo | Velocidad |
|--------------|--------|-----------|
| **Local CPU** (i7) | ~15 min | 0.33x |
| **Local GPU** (RTX 4060) | ~1.5 min | 3.3x |
| **Docker CPU** | ~16 min | 0.31x |
| **Docker GPU** | ~1.6 min | 3.1x |

**Modelo**: Whisper `tiny`  
**Overhead Docker**: ~5-10%

### Modelo Whisper vs Calidad

| Modelo | Tamaño | GPU VRAM | Calidad (WER) | Velocidad |
|--------|--------|----------|---------------|-----------|
| `tiny` | 39M | 1GB | ~10% error | 32x ⚡ |
| `base` | 74M | 1GB | ~8% error | 16x |
| `small` | 244M | 2GB | ~6% error | 6x |
| `medium` | 769M | 5GB | ~4% error | 2x ✅ |
| `large` | 1550M | 10GB | ~3% error | 1x |

**Recomendado para RTX 4060 (8GB)**: `medium`

---

## 🔧 Configuración Avanzada

### Variables de Entorno (`.env`)

```bash
# ========================================
# API Keys
# ========================================
OPENAI_API_KEY=sk-proj-...
HUGGINGFACE_TOKEN=hf_...

# ========================================
# LLM Configuration
# ========================================
# LM Studio local:
OPENAI_BASE_URL=http://localhost:1234/v1
# OpenAI cloud:
# OPENAI_BASE_URL=https://api.openai.com/v1

GPT_MODEL=gpt-4
# Alternativas: gpt-3.5-turbo, local-model

# ========================================
# Whisper Configuration
# ========================================
WHISPER_MODEL=medium
# Opciones: tiny, base, small, medium, large

# ========================================
# Audio Processing
# ========================================
SAMPLE_RATE=16000
MIN_SILENCE_LEN=500
SILENCE_THRESH=-40
```

### Docker con LM Studio Local

**docker-compose.yml:**
```yaml
environment:
  # Windows/WSL2:
  - OPENAI_BASE_URL=http://host.docker.internal:1234/v1
  
  # Linux:
  # - OPENAI_BASE_URL=http://172.17.0.1:1234/v1
```

### Persistir Modelos Whisper

Evita descargar modelos cada vez:

**docker-compose.yml:**
```yaml
volumes:
  - ./data:/app/data
  - ./output:/app/output
  - whisper-cache:/root/.cache/whisper  # Nuevo

volumes:
  whisper-cache:
```

---

## 📝 Checklist de Deployment

### Pre-deployment
- [ ] `.env` con API keys configuradas
- [ ] Audios en `./data/audios/MOVIL/`
- [ ] Docker Desktop instalado y corriendo
- [ ] GPU drivers actualizados (si aplica)
- [ ] NVIDIA Container Toolkit instalado (GPU)

### Build
- [ ] `.\docker-run.ps1 build` exitoso
- [ ] `.\docker-run.ps1 gpu-test` pasa (GPU)
- [ ] `.\docker-run.ps1 test` pasa

### Production
- [ ] Volúmenes persistentes configurados
- [ ] Variables de entorno validadas
- [ ] Logs configurados (`./logs/`)
- [ ] Monitoreo configurado

### Post-deployment
- [ ] Verificar outputs en `./output/`
- [ ] Revisar logs de errores
- [ ] Validar métricas de calidad
- [ ] Backup de resultados

---

## 🆘 Troubleshooting Común

### Docker no inicia
```powershell
# Verificar servicios de Windows
Get-Service *docker* | Restart-Service

# Reiniciar Docker Desktop
# Asegurarse de que WSL2 está activo
```

### GPU no se detecta en Docker
```powershell
# Verificar drivers en host
nvidia-smi

# Verificar en Docker
docker run --rm --gpus all nvidia/cuda:12.1.0-base-ubuntu22.04 nvidia-smi

# Si falla, reinstalar NVIDIA Container Toolkit (ver arriba)
```

### "Out of memory" con GPU
```python
# Usar modelo más pequeño
agent = TranscriptionAgent(whisper_model='small', use_gpu=True)

# O procesar en CPU
agent = TranscriptionAgent(whisper_model='medium', use_gpu=False)
```

### LM Studio no accesible
```bash
# En .env, usar:
# Windows/Mac:
OPENAI_BASE_URL=http://host.docker.internal:1234/v1

# Linux:
OPENAI_BASE_URL=http://172.17.0.1:1234/v1

# Verificar que LM Studio escucha en 0.0.0.0, no solo localhost
```

### Builds muy lentos
```powershell
# Limpiar cache de Docker
docker system prune -a

# Usar build con cache
docker-compose build --no-cache agentaudio
```

---

## 🎯 Próximos Pasos

### Optimizaciones
1. Implementar queue system (Celery + Redis)
2. API REST con FastAPI
3. Web UI con Streamlit/Gradio
4. Autoscaling con Kubernetes
5. Monitoring con Prometheus/Grafana

### Mejoras de Modelo
1. Fine-tuning Whisper en español call center
2. Optimización de prompts LLM
3. Speaker identification más precisa
4. Detección de emociones

### Integraciones
1. CRM integration (Salesforce, Zendesk)
2. Cloud storage (S3, Azure Blob)
3. Webhooks para procesamiento asíncrono
4. Dashboard de analítica en tiempo real

---

## 📚 Referencias

- **Docker**: [DOCKER_README.md](DOCKER_README.md)
- **Configuración**: [config.py](config.py)
- **Tests**: [test_transcription.py](test_transcription.py)
- **Notebook**: [analisis_audios_mejorado.ipynb](analisis_audios_mejorado.ipynb)
- **Copilot Guide**: [.github/copilot-instructions.md](.github/copilot-instructions.md)

---

**¿Preguntas?** Revisa [QUICKSTART.md](QUICKSTART.md) para más detalles.
