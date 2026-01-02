# Dockerfile para Agentaudio - Sistema de análisis de audios con IA
# Soporta CUDA para aceleración por GPU

FROM nvidia/cuda:12.1.0-cudnn8-runtime-ubuntu22.04

# Metadatos
LABEL maintainer="Agentaudio Team"
LABEL description="Audio transcription and quality analysis with Whisper and LLM"

# Variables de entorno
ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    python3.11 \
    python3.11-dev \
    python3-pip \
    ffmpeg \
    libsndfile1 \
    git \
    wget \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Crear enlace simbólico para python
RUN ln -sf /usr/bin/python3.11 /usr/bin/python

# Establecer directorio de trabajo
WORKDIR /app

# Copiar requirements primero (para aprovechar cache de Docker)
COPY requirements.txt .

# Instalar dependencias de Python (incluye PyTorch CUDA de requirements.txt)
# --no-hash-checking para evitar fallos por corrupción en red lenta
RUN pip3 install --no-cache-dir --default-timeout=1000 --disable-pip-version-check \
    -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cu121 || \
    pip3 install --no-cache-dir --default-timeout=1000 -r requirements.txt \
    --extra-index-url https://download.pytorch.org/whl/cu121 --no-deps --force-reinstall

# Copiar código de la aplicación
COPY agents/ ./agents/
COPY prompt/ ./prompt/
COPY config.py .
COPY test_system.py .
COPY test_transcription.py .
COPY test_quality_analysis.py .
COPY visualize_transcription_metrics.py .

# Crear directorios necesarios
RUN mkdir -p data/audios/MOVIL \
    data/audios/RETENCIONES \
    output/transcriptions \
    output/greeting_analysis \
    output/tmp \
    logs

# Copiar archivo .env si existe (opcional, se puede montar como volumen)
COPY .env* ./ 2>/dev/null || true

# Verificar instalación
RUN python -c "import torch; print(f'PyTorch {torch.__version__}'); print(f'CUDA available: {torch.cuda.is_available()}')"

# Exponer puerto para Jupyter (opcional)
EXPOSE 8888

# Punto de entrada por defecto: modo interactivo bash
CMD ["/bin/bash"]
