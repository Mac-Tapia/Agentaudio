# 🐳 Agentaudio - Despliegue en Docker

Guía completa para ejecutar Agentaudio en contenedores Docker con soporte GPU.

## 📋 Requisitos Previos

### Windows
1. **Docker Desktop** (con WSL2)
   ```powershell
   # Descargar e instalar desde:
   https://www.docker.com/products/docker-desktop/
   ```

2. **NVIDIA Container Toolkit** (para soporte GPU)
   ```powershell
   # En WSL2 Ubuntu:
   distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
   curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
   curl -s -L https://nvidia.github.io/libnvidia-container/$distribution/libnvidia-container.list | \
     sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
     sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list
   
   sudo apt-get update
   sudo apt-get install -y nvidia-container-toolkit
   sudo nvidia-ctk runtime configure --runtime=docker
   sudo systemctl restart docker
   ```

3. **Verificar GPU en Docker**
   ```powershell
   docker run --rm --gpus all nvidia/cuda:12.1.0-base-ubuntu22.04 nvidia-smi
   ```

## 🚀 Inicio Rápido

### Opción 1: Script PowerShell (Recomendado)

```powershell
# 1. Construir imagen
.\docker-run.ps1 build

# 2. Iniciar contenedor
.\docker-run.ps1 start

# 3. Abrir shell interactivo
.\docker-run.ps1 shell

# Dentro del contenedor:
python test_transcription.py
```

### Opción 2: Docker Compose Manual

```powershell
# Construir
docker-compose build

# Iniciar en modo interactivo
docker-compose run --rm agentaudio

# Dentro del contenedor:
python test_system.py
python test_transcription.py
```

### Opción 3: Docker Run Directo

```powershell
# Construir
docker build -t agentaudio:latest .

# Ejecutar con GPU
docker run --rm --gpus all -it \
  -v ${PWD}/data:/app/data \
  -v ${PWD}/output:/app/output \
  -v ${PWD}/.env:/app/.env:ro \
  agentaudio:latest
```

## 📂 Estructura de Volúmenes

El contenedor monta estos directorios del host:

```
./data       → /app/data       (audios de entrada)
./output     → /app/output     (transcripciones, análisis)
./logs       → /app/logs       (logs del sistema)
./.env       → /app/.env       (configuración)
```

## 🎯 Comandos Disponibles

### Gestión de Contenedores

```powershell
# Construir imagen
.\docker-run.ps1 build

# Iniciar contenedor (background)
.\docker-run.ps1 start

# Detener contenedor
.\docker-run.ps1 stop

# Ver logs
.\docker-run.ps1 logs

# Shell interactivo
.\docker-run.ps1 shell
```

### Tests y Verificación

```powershell
# Test completo del sistema
.\docker-run.ps1 test

# Verificar GPU
.\docker-run.ps1 gpu-test

# Dentro del contenedor:
python test_transcription.py    # Test transcripción
python test_quality_analysis.py # Test análisis LLM
python test_full_system.py      # Pipeline completo
```

### Jupyter Notebook

```powershell
# Iniciar Jupyter en puerto 8889
.\docker-run.ps1 jupyter

# Acceder desde el navegador:
http://localhost:8889
```

## 🔧 Configuración

### Variables de Entorno

Edita `.env` en el host (se monta en el contenedor):

```bash
# API Keys
OPENAI_API_KEY=sk-...
HUGGINGFACE_TOKEN=hf_...

# LLM Local (LM Studio)
OPENAI_BASE_URL=http://host.docker.internal:1234/v1
GPT_MODEL=gpt-4

# Whisper
WHISPER_MODEL=medium
```

### Sin GPU (CPU only)

Modifica `docker-compose.yml`:

```yaml
services:
  agentaudio:
    # Comentar sección deploy:
    # deploy:
    #   resources:
    #     reservations:
    #       devices:
    #         - driver: nvidia
```

Luego reconstruir:
```powershell
.\docker-run.ps1 build
```

## 📊 Ejemplos de Uso

### 1. Transcribir un Audio

```powershell
# Iniciar contenedor
.\docker-run.ps1 shell

# Dentro del contenedor:
python -c "
from agents.transcription_agent import TranscriptionAgent
import config

agent = TranscriptionAgent(whisper_model='medium', use_gpu=True)
result = agent.process_audio('data/audios/MOVIL/audio1.wav')
print(result['full_text'])
"
```

### 2. Procesamiento en Lote

```bash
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
```

### 3. Jupyter Interactivo

```powershell
# Iniciar Jupyter
.\docker-run.ps1 jupyter

# Abrir en navegador: http://localhost:8889
# Abrir: analisis_audios_mejorado.ipynb
```

## 🐛 Troubleshooting

### GPU no detectada

```powershell
# Verificar drivers NVIDIA en host
nvidia-smi

# Verificar Docker GPU support
docker run --rm --gpus all nvidia/cuda:12.1.0-base-ubuntu22.04 nvidia-smi

# Verificar en contenedor
.\docker-run.ps1 gpu-test
```

### Error "Cannot connect to Docker daemon"

```powershell
# Iniciar Docker Desktop
# Esperar a que esté completamente iniciado
# Reintentar comando
```

### Modelos Whisper no se descargan

```bash
# Dentro del contenedor, descargar manualmente:
python -c "import whisper; whisper.load_model('medium')"
```

### LM Studio no accesible desde contenedor

En `.env`, usar:
```bash
# Windows/WSL2:
OPENAI_BASE_URL=http://host.docker.internal:1234/v1

# Linux:
OPENAI_BASE_URL=http://172.17.0.1:1234/v1
```

### Falta ffmpeg

El Dockerfile ya incluye ffmpeg, pero si hay problemas:

```bash
# Dentro del contenedor:
apt-get update && apt-get install -y ffmpeg
```

## 🔄 Actualizar Imagen

```powershell
# Detener contenedor actual
.\docker-run.ps1 stop

# Reconstruir imagen
.\docker-run.ps1 build

# Reiniciar
.\docker-run.ps1 start
```

## 📦 Producción

### Build optimizado

```dockerfile
# Crear Dockerfile.prod con multi-stage build
FROM nvidia/cuda:12.1.0-cudnn8-runtime-ubuntu22.04 AS builder
# ... instalar dependencias ...

FROM nvidia/cuda:12.1.0-cudnn8-runtime-ubuntu22.04
COPY --from=builder /usr/local /usr/local
# ... copiar solo lo necesario ...
```

### Ejecutar como servicio

```powershell
# Iniciar en background
docker-compose up -d agentaudio

# Ver logs
docker-compose logs -f agentaudio

# Detener
docker-compose down
```

## 🚢 Despliegue en Servidor

### Docker Swarm (cluster)

```bash
docker swarm init
docker stack deploy -c docker-compose.yml agentaudio
```

### Kubernetes

```bash
# Convertir docker-compose a K8s
kompose convert -f docker-compose.yml

# Aplicar manifiestos
kubectl apply -f agentaudio-deployment.yaml
kubectl apply -f agentaudio-service.yaml
```

## 📚 Recursos

- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/)
- [Docker Compose](https://docs.docker.com/compose/)
- [Whisper Documentation](https://github.com/openai/whisper)

## 💡 Tips

1. **Cache de modelos**: Los modelos Whisper se descargan al primer uso. Considera crear un volumen persistente:
   ```yaml
   volumes:
     - whisper-cache:/root/.cache/whisper
   ```

2. **Logs persistentes**: Ya configurado en `./logs`

3. **Performance**: GPU acelera 10-20x vs CPU para modelos medium/large

4. **Memoria**: Modelo `large` requiere ~10GB GPU RAM. Usa `medium` para RTX 4060.

5. **Networking**: LM Studio en host accesible vía `host.docker.internal` en Windows/Mac.
