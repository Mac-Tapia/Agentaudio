"""
Prueba rápida del sistema con GPU
"""
import torch
import config
from pathlib import Path

print("="*70)
print("🔍 VERIFICACIÓN DEL SISTEMA CON GPU")
print("="*70)

# 1. Verificar PyTorch y CUDA
print(f"\n📦 PyTorch:")
print(f"   Versión: {torch.__version__}")
print(f"   CUDA disponible: {torch.cuda.is_available()}")
if torch.cuda.is_available():
    print(f"   CUDA version: {torch.version.cuda}")
    print(f"   GPU: {torch.cuda.get_device_name(0)}")
    print(f"   Memoria GPU: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.2f} GB")

# 2. Verificar dependencias
print(f"\n📚 Verificando dependencias críticas:")
try:
    import whisper
    print(f"   ✅ Whisper instalado")
except ImportError:
    print(f"   ❌ Whisper no instalado")

try:
    from pyannote.audio import Pipeline
    print(f"   ✅ pyannote.audio instalado")
except ImportError:
    print(f"   ❌ pyannote.audio no instalado")

try:
    from agents.transcription_agent import TranscriptionAgent
    print(f"   ✅ TranscriptionAgent disponible")
except ImportError as e:
    print(f"   ❌ TranscriptionAgent error: {e}")

# 3. Verificar archivos de audio
print(f"\n📁 Verificando archivos de audio:")
audio_files = list(config.AUDIO_DIR.glob("*.wav"))
print(f"   Archivos encontrados: {len(audio_files)}")
if audio_files:
    smallest = min(audio_files, key=lambda x: x.stat().st_size)
    print(f"   Archivo más pequeño: {smallest.name}")
    print(f"   Tamaño: {smallest.stat().st_size / 1024:.1f} KB")

# 4. Test rápido con GPU
print(f"\n🧪 Test de GPU:")
try:
    # Crear un tensor en GPU
    x = torch.randn(1000, 1000).cuda()
    y = torch.randn(1000, 1000).cuda()
    z = x @ y
    print(f"   ✅ Operación en GPU exitosa")
    print(f"   Resultado shape: {z.shape}")
except Exception as e:
    print(f"   ❌ Error en GPU: {e}")

print(f"\n" + "="*70)
print(f"✅ Sistema listo para transcripción con GPU")
print(f"="*70)
