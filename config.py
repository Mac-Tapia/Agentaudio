"""
Configuracion central para el sistema de transcripcion y analisis de audios
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Rutas base
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
AUDIO_DIR = DATA_DIR / "audios" / "MOVIL"
OUTPUT_DIR = BASE_DIR / "output"
TEMPORAL_DIR = OUTPUT_DIR / "tmp"
TRANSCRIPTION_DIR = OUTPUT_DIR / "transcriptions"
GREETING_DIR = OUTPUT_DIR / "greeting_analysis"
PROMPT_DIR = BASE_DIR / "prompt"

# Archivo de criterios JSON
CRITERIOS_JSON = PROMPT_DIR / "indicaciones_gestion_requerimiento.json"
QUALITY_PROMPTS_JSON = PROMPT_DIR / "quality_agent_prompts.json"

# API Keys
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "not-needed")
HUGGINGFACE_TOKEN = os.getenv("HUGGINGFACE_TOKEN", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "http://localhost:1234/v1")

# Configuracion de modelos
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "medium")  # tiny, base, small, medium, large
GPT_MODEL = os.getenv("GPT_MODEL", "lmstudio-community/Meta-Llama-3-8B-Instruct")
#lmstudio-community/Meta-Llama-3-8B-Instruct
#dolphin-2.9.3-mistral-nemo-12b-llamacppfixed
# Configuracion de audio
SAMPLE_RATE = 16000  # Hz
MIN_SILENCE_LEN = 1000  # ms - duracion minima de silencio para considerar
SILENCE_THRESH = -40  # dB - umbral de silencio
HOLD_TONE_FREQ_RANGE = (400, 600)  # Hz - rango de frecuencias de tonos de espera

# Configuracion de diarizacion
MIN_SPEAKERS = 2
MAX_SPEAKERS = 5

# Configuracion de analisis
GREETING_TIMEOUT = 60  # segundos - tiempo maximo para detectar saludo inicial
MIN_CONFIDENCE_SCORE = 0.7  # umbral minimo de confianza para transcripcion

# Crear directorios si no existen
for directory in [AUDIO_DIR, TRANSCRIPTION_DIR, GREETING_DIR, PROMPT_DIR, TEMPORAL_DIR]:
    directory.mkdir(parents=True, exist_ok=True)
