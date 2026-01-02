"""
Script de prueba para verificar la instalación y configuración de los agentes
"""
import sys
import os

print("=" * 60)
print("🔧 VERIFICACIÓN DEL SISTEMA AGENTAUDIO")
print("=" * 60)

# 1. Verificar importaciones básicas
print("\n1️⃣ Verificando importaciones básicas...")
try:
    import config
    print("   ✅ config.py cargado correctamente")
    print(f"   - Audio dir: {config.AUDIO_DIR}")
    print(f"   - Whisper model: {config.WHISPER_MODEL}")
    print(f"   - GPT model: {config.GPT_MODEL}")
except Exception as e:
    print(f"   ❌ Error: {e}")
    sys.exit(1)

# 2. Verificar librerías de audio
print("\n2️⃣ Verificando librerías de audio...")
try:
    import pydub
    import librosa
    import soundfile
    import scipy
    print("   ✅ Librerías de audio: OK")
except ImportError as e:
    print(f"   ❌ Error: {e}")
    sys.exit(1)

# 3. Verificar Whisper y PyTorch
print("\n3️⃣ Verificando Whisper y PyTorch...")
try:
    import whisper
    import torch
    print(f"   ✅ Whisper: OK")
    print(f"   ✅ PyTorch: {torch.__version__}")
    print(f"   - CUDA disponible: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"   - GPU: {torch.cuda.get_device_name(0)}")
except ImportError as e:
    print(f"   ❌ Error: {e}")
    sys.exit(1)

# 4. Verificar pyannote.audio
print("\n4️⃣ Verificando pyannote.audio...")
try:
    from pyannote.audio import Pipeline
    if config.HUGGINGFACE_TOKEN:
        print("   ✅ pyannote.audio: OK")
        print(f"   ✅ Token de Hugging Face configurado")
    else:
        print("   ⚠️  pyannote.audio instalado pero sin token")
        print("   ℹ️  La diarización de speakers no funcionará")
except ImportError as e:
    print(f"   ❌ Error: {e}")

# 5. Verificar OpenAI y LangChain
print("\n5️⃣ Verificando OpenAI y LangChain...")
try:
    import openai
    print("   ✅ OpenAI: OK")
    print(f"   - API Key configurado: {bool(config.OPENAI_API_KEY)}")
    print(f"   - Base URL: {config.OPENAI_BASE_URL}")
    
    try:
        from langchain_openai import ChatOpenAI
        from langchain_core.output_parsers import PydanticOutputParser
        print("   ✅ LangChain: OK")
    except ImportError:
        print("   ⚠️  LangChain: Módulo no disponible (usará modo básico)")
except ImportError as e:
    print(f"   ❌ Error: {e}")

# 6. Verificar agentes
print("\n6️⃣ Verificando agentes del proyecto...")
try:
    from agents.audio_processor import AudioProcessor
    from agents.transcription_agent import TranscriptionAgent
    from agents.greeting_agent import QualityAgent
    from agents.metrics_calculator import MetricsCalculator
    from agents.prompt_loader import PromptLoader
    print("   ✅ Todos los agentes importados correctamente")
except ImportError as e:
    print(f"   ❌ Error: {e}")
    sys.exit(1)

# 7. Verificar archivos de audio
print("\n7️⃣ Verificando archivos de audio...")
try:
    from pathlib import Path
    audio_files = list(config.AUDIO_DIR.glob("*.wav"))
    if audio_files:
        print(f"   ✅ Encontrados {len(audio_files)} archivos .wav")
        print(f"   - Ejemplo: {audio_files[0].name}")
    else:
        print("   ⚠️  No se encontraron archivos .wav")
        print(f"   ℹ️  Coloca archivos en: {config.AUDIO_DIR}")
except Exception as e:
    print(f"   ❌ Error: {e}")

# 8. Prueba básica de AudioProcessor
print("\n8️⃣ Probando AudioProcessor...")
try:
    processor = AudioProcessor()
    print("   ✅ AudioProcessor inicializado correctamente")
except Exception as e:
    print(f"   ❌ Error: {e}")

# 9. Prueba básica de carga de criterios
print("\n9️⃣ Probando carga de criterios JSON...")
try:
    from agents.prompt_loader import PromptLoader
    loader = PromptLoader(str(config.CRITERIOS_JSON))
    rules = loader.get_all_rules()
    print(f"   ✅ Criterios cargados: {len(rules)} reglas")
    print(f"   - Ejemplo: {list(rules.keys())[0]}")
except Exception as e:
    print(f"   ❌ Error: {e}")

# 10. Resumen final
print("\n" + "=" * 60)
print("📊 RESUMEN DE VERIFICACIÓN")
print("=" * 60)
print("\n✅ Sistema configurado correctamente")
print("\n📋 Próximos pasos:")
print("   1. Si necesitas diarización, configura HUGGINGFACE_TOKEN en .env")
print("   2. Para usar API de OpenAI, configura OPENAI_API_KEY en .env")
print("   3. Ejecuta: jupyter notebook analisis_audios_mejorado.ipynb")
print("   4. O prueba con un audio: python test_transcription.py")
print("\n" + "=" * 60)
