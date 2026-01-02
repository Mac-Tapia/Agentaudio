"""
Script de prueba simple para transcribir un audio
"""
import sys
from pathlib import Path
import config
from agents.audio_processor import AudioProcessor
from agents.transcription_agent import TranscriptionAgent

print("=" * 60)
print("🎤 PRUEBA DE TRANSCRIPCIÓN DE AUDIO")
print("=" * 60)

# Buscar primer archivo de audio
audio_files = list(config.AUDIO_DIR.glob("*.wav"))

if not audio_files:
    print("\n❌ No se encontraron archivos .wav en:", config.AUDIO_DIR)
    print("   Coloca archivos de audio en data/audios/MOVIL/")
    sys.exit(1)

# Tomar el primer audio
audio_file = audio_files[0]
print(f"\n📁 Archivo seleccionado: {audio_file.name}")
print(f"   Tamaño: {audio_file.stat().st_size / 1024:.1f} KB")

# Inicializar agente
print("\n🔧 Inicializando agente de transcripción...")
print("   - Modelo Whisper: tiny (rápido, para pruebas)")
print("   - Dispositivo: GPU (CUDA)")
print("   - Diarización: Desactivada (sin token de HuggingFace)")

try:
    agent = TranscriptionAgent(whisper_model="tiny", use_gpu=True)
    print("   ✅ Agente inicializado correctamente")
except Exception as e:
    print(f"   ❌ Error al inicializar: {e}")
    sys.exit(1)

# Procesar audio
print("\n🎵 Procesando audio (esto puede tomar unos minutos)...")
print("   Pasos:")
print("   1. Cargar audio")
print("   2. Eliminar silencios")
print("   3. Transcribir con Whisper")
print("   4. Calcular métricas")

try:
    result = agent.process_audio(str(audio_file))
    
    print("\n✅ Transcripción completada!")
    print("\n" + "=" * 60)
    print("📊 RESULTADOS")
    print("=" * 60)
    
    # Mostrar texto transcrito
    print("\n📝 Texto transcrito:")
    print("-" * 60)
    full_text = result.get('full_text', '')
    if len(full_text) > 500:
        print(full_text[:500] + "...")
    else:
        print(full_text)
    
    # Mostrar métricas
    metrics = result.get('metrics', {})
    overall = metrics.get('overall_metrics', {})
    
    print("\n" + "-" * 60)
    print("📈 Métricas:")
    print(f"   - Duración del audio: {overall.get('audio_duration_seconds', 0):.1f} segundos")
    print(f"   - Tiempo de procesamiento: {overall.get('processing_time_seconds', 0):.1f} segundos")
    print(f"   - Calidad: {metrics.get('quality_score', 0):.1f}%")
    print(f"   - Segmentos: {len(result.get('segments', []))}")
    
    # Guardar resultado
    output_file = config.TRANSCRIPTION_DIR / f"{audio_file.stem}_transcription.json"
    agent.save_transcription(result, str(output_file))
    print(f"\n💾 Resultado guardado en:")
    print(f"   {output_file}")
    
    print("\n" + "=" * 60)
    print("✅ Prueba completada exitosamente")
    print("=" * 60)
    
except Exception as e:
    print(f"\n❌ Error durante la transcripción: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n💡 Sugerencias:")
print("   - Para mejor calidad, usa whisper_model='medium' o 'large'")
print("   - Para diarización de speakers, configura HUGGINGFACE_TOKEN")
print("   - Prueba el notebook: jupyter notebook analisis_audios_mejorado.ipynb")
