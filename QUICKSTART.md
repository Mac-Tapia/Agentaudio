# 🎯 GUÍA RÁPIDA DE USO - AGENTAUDIO

## ✅ Estado del Sistema
**Sistema instalado y verificado correctamente** ✓

---

## 🚀 Comandos Rápidos

### Activar entorno virtual
```powershell
.\venv\Scripts\Activate.ps1
```

### Verificar instalación
```powershell
python test_system.py
```

### Transcribir un audio (prueba rápida)
```powershell
python test_transcription.py
```

### Analizar calidad (prueba rápida)
```powershell
python test_quality_analysis.py
```

### Abrir Jupyter Notebook
```powershell
jupyter notebook analisis_audios_mejorado.ipynb
```

---

## 📁 Estructura de Archivos

```
Agentaudio/
├── .env                              # ✅ Configuración (creado)
├── venv/                             # ✅ Entorno virtual (activo)
│
├── data/audios/MOVIL/                # 📁 50 archivos de audio
├── output/
│   ├── transcriptions/               # 📝 Transcripciones generadas
│   └── greeting_analysis/            # 📊 Análisis de calidad
│
├── agents/                           # 🤖 Módulos del sistema
│   ├── audio_processor.py
│   ├── transcription_agent.py
│   ├── greeting_agent.py
│   └── ...
│
├── prompt/                           # 📋 Criterios de evaluación
│   ├── indicaciones_gestion_requerimiento.json
│   └── quality_agent_prompts.json
│
├── test_system.py                    # ✅ Script de verificación
├── test_transcription.py             # ✅ Prueba de transcripción
└── test_quality_analysis.py          # ✅ Prueba de análisis
```

---

## 🎓 Workflows Principales

### Workflow 1: Transcripción Individual
```python
from agents.transcription_agent import TranscriptionAgent

# Inicializar con modelo tiny (rápido) o medium (mejor calidad)
agent = TranscriptionAgent(whisper_model="tiny", use_gpu=False)

# Procesar un audio
result = agent.process_audio("data/audios/MOVIL/mi_audio.wav")

# Guardar resultado
agent.save_transcription(result, "output/transcriptions/resultado.json")
```

### Workflow 2: Transcripción en Lote
```python
from agents.transcription_agent import TranscriptionAgent

agent = TranscriptionAgent(whisper_model="medium", use_gpu=False)

# Procesar todos los audios en la carpeta
results = agent.process_directory(
    audio_dir="data/audios/MOVIL",
    output_dir="output/transcriptions"
)
```

### Workflow 3: Análisis de Calidad
```python
from agents.greeting_agent import QualityAgent

# Modo sin IA (basado en reglas)
agent = QualityAgent(use_ai=False)

# Procesar una transcripción
result = agent.process_transcription_file(
    "output/transcriptions/mi_audio_transcription.json"
)

# O procesar todas
results = agent.process_directory()
```

### Workflow 4: Pipeline Completo (Notebook)
```powershell
jupyter notebook analisis_audios_mejorado.ipynb
```

Ejecuta las celdas en orden:
1. Configuración
2. Transcripción de audios
3. Análisis de calidad
4. Visualizaciones
5. Exportación de reportes

---

## ⚙️ Configuración del .env

### Configuración Actual (Básica)
```env
OPENAI_API_KEY=not-needed
HUGGINGFACE_TOKEN=
WHISPER_MODEL=tiny
GPT_MODEL=lmstudio-community/Meta-Llama-3-8B-Instruct
OPENAI_BASE_URL=http://localhost:1234/v1
```

### Para Producción (Mejorada)
```env
# API de OpenAI (para mejor transcripción y análisis)
OPENAI_API_KEY=sk-tu_clave_aqui

# Token de Hugging Face (para diarización de speakers)
HUGGINGFACE_TOKEN=hf_tu_token_aqui

# Modelos (medium o large para mejor calidad)
WHISPER_MODEL=medium
GPT_MODEL=gpt-4-turbo-preview

# URL base de OpenAI (o LM Studio local)
OPENAI_BASE_URL=https://api.openai.com/v1
```

**Obtener claves:**
- OpenAI: https://platform.openai.com/api-keys
- Hugging Face: https://huggingface.co/settings/tokens
  - Acepta TOS: https://huggingface.co/pyannote/speaker-diarization-3.1

---

## 📊 Modelos de Whisper

| Modelo | Tamaño | Velocidad | Calidad | Uso Recomendado |
|--------|--------|-----------|---------|-----------------|
| tiny   | 39 MB  | ⚡⚡⚡⚡⚡ | ⭐⭐ | Pruebas rápidas |
| base   | 74 MB  | ⚡⚡⚡⚡ | ⭐⭐⭐ | Demos |
| small  | 244 MB | ⚡⚡⚡ | ⭐⭐⭐⭐ | Español general |
| medium | 769 MB | ⚡⚡ | ⭐⭐⭐⭐⭐ | **Recomendado** |
| large  | 1550 MB| ⚡ | ⭐⭐⭐⭐⭐ | Máxima precisión |

Cambiar modelo en `.env`:
```env
WHISPER_MODEL=medium
```

---

## 🔧 Solución de Problemas

### Error: "No module named 'whisper'"
```powershell
pip install openai-whisper
```

### Error: "CUDA out of memory"
Cambiar a modelo más pequeño o usar CPU:
```python
agent = TranscriptionAgent(whisper_model="small", use_gpu=False)
```

### Error: "Hugging Face authentication"
1. Obtener token: https://huggingface.co/settings/tokens
2. Agregar a `.env`: `HUGGINGFACE_TOKEN=hf_xxxxx`
3. Aceptar TOS: https://huggingface.co/pyannote/speaker-diarization-3.1

### Sin diarización de speakers
Normal si no tienes `HUGGINGFACE_TOKEN`. El sistema funcionará pero no identificará speakers individuales.

### FFmpeg no encontrado
No crítico. El sistema usa métodos alternativos (soundfile, scipy). Opcional instalar:
- Descarga: https://ffmpeg.org/download.html
- Agregar al PATH de Windows

---

## 📈 Métricas Generadas

### Transcripción
- ✅ Quality score (0-100%)
- ✅ Confianza promedio
- ✅ Distribución por speaker
- ✅ Tiempo de procesamiento
- ✅ Silencios eliminados

### Análisis de Calidad
- ✅ Evaluación de 11 reglas
- ✅ Puntuación global
- ✅ Cumplimiento/No cumplimiento
- ✅ Razones y evidencias
- ✅ Recomendaciones

---

## 💡 Tips y Mejores Prácticas

1. **Procesar en lote:** Más eficiente que uno por uno
2. **Verificar calidad audio:** Archivos claros = mejores resultados
3. **Usar modelo adecuado:** `tiny` para pruebas, `medium` para producción
4. **Guardar transcripciones:** Reutilizables para múltiples análisis
5. **Revisar criterios:** Ajustar reglas en JSON según necesidades

---

## 📞 Soporte

1. **Verificar instalación:** `python test_system.py`
2. **Revisar logs:** Los scripts muestran errores detallados
3. **Consultar README:** Documentación completa
4. **Revisar VERIFICATION_REPORT.md:** Estado detallado del sistema

---

## ✨ Recursos Adicionales

- 📖 **README.md** - Documentación completa
- 📊 **VERIFICATION_REPORT.md** - Estado de verificación
- 🤖 **.github/copilot-instructions.md** - Guía para IA
- 📓 **analisis_audios_mejorado.ipynb** - Notebook interactivo

---

**¡Sistema listo para usar! 🚀**
