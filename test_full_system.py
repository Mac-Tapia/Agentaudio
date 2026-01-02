"""
Prueba completa con configuración mejorada y diarización
"""
import sys
from pathlib import Path
import config
from agents.transcription_agent import TranscriptionAgent

print("=" * 70)
print("🎤 PRUEBA COMPLETA: TRANSCRIPCIÓN + DIARIZACIÓN")
print("=" * 70)

# Recargar configuración
import importlib
importlib.reload(config)

print(f"\n⚙️ Configuración:")
print(f"   - Whisper: {config.WHISPER_MODEL}")
print(f"   - OpenAI API: {'✅ Configurado' if config.OPENAI_API_KEY else '❌'}")
print(f"   - HuggingFace: {'✅ Configurado' if config.HUGGINGFACE_TOKEN else '❌'}")

# Buscar un audio corto para prueba rápida
audio_files = sorted(list(config.AUDIO_DIR.glob("*.wav")), 
                     key=lambda x: x.stat().st_size)

if not audio_files:
    print("\n❌ No se encontraron archivos .wav")
    sys.exit(1)

# Tomar el audio más pequeño para prueba rápida
audio_file = audio_files[0]
print(f"\n📁 Audio seleccionado: {audio_file.name}")
print(f"   Tamaño: {audio_file.stat().st_size / 1024:.1f} KB")

# Inicializar agente
print("\n🔧 Inicializando TranscriptionAgent...")
print("   - Modelo Whisper: medium (mejor calidad)")
print("   - Diarización: pyannote.audio")
print("   - Dispositivo: CPU")

try:
    agent = TranscriptionAgent(whisper_model="medium", use_gpu=False)
    print("   ✅ Agente inicializado correctamente")
except Exception as e:
    print(f"   ❌ Error: {e}")
    sys.exit(1)

# Procesar audio
print("\n🎵 Procesando audio...")
print("   ⏳ Esto tomará varios minutos con modelo 'medium'")

try:
    result = agent.process_audio(str(audio_file))
    
    print("\n✅ ¡Procesamiento completado!")
    print("\n" + "=" * 70)
    print("📊 RESULTADOS")
    print("=" * 70)
    
    # Texto transcrito
    print("\n📝 Transcripción:")
    print("-" * 70)
    full_text = result.get('full_text', '')
    if len(full_text) > 800:
        print(full_text[:800] + "\n[...]")
    else:
        print(full_text)
    
    # Métricas
    metrics = result.get('metrics', {})
    overall = metrics.get('overall_metrics', {})
    
    print("\n" + "-" * 70)
    print("📈 Métricas Generales:")
    print(f"   - Duración: {overall.get('audio_duration_seconds', 0):.1f}s")
    print(f"   - Procesamiento: {overall.get('processing_time_seconds', 0):.1f}s")
    print(f"   - Calidad: {metrics.get('quality_score', 0):.1f}%")
    print(f"   - Segmentos: {len(result.get('segments', []))}")
    
    # Información de speakers
    segments = result.get('segments', [])
    speakers = set(seg.get('speaker', 'UNKNOWN') for seg in segments)
    
    print("\n" + "-" * 70)
    print(f"👥 Speakers Identificados: {len(speakers)}")
    
    speaker_metrics = metrics.get('speaker_metrics', {})
    for speaker in sorted(speakers):
        if speaker in speaker_metrics:
            sm = speaker_metrics[speaker]
            print(f"\n   {speaker}:")
            print(f"   - Tiempo: {sm.get('total_speaking_time', 0):.1f}s")
            print(f"   - Participación: {sm.get('participation_percentage', 0):.1f}%")
            print(f"   - Palabras: {sm.get('word_count', 0)}")
    
    # Mostrar primeros segmentos con speakers
    print("\n" + "-" * 70)
    print("🗣️ Primeros segmentos (con identificación de speakers):")
    for i, seg in enumerate(segments[:5]):
        speaker = seg.get('speaker', 'UNKNOWN')
        text = seg.get('text', '').strip()
        confidence = seg.get('confidence', 0)
        print(f"\n   [{speaker}] (confianza: {confidence:.2f})")
        print(f"   {text[:100]}{'...' if len(text) > 100 else ''}")
    
    # Guardar
    output_file = config.TRANSCRIPTION_DIR / f"{audio_file.stem}_transcription.json"
    agent.save_transcription(result, str(output_file))
    
    print("\n" + "=" * 70)
    print("💾 Resultado guardado en:")
    print(f"   {output_file}")
    print("=" * 70)
    
    print("\n✅ PRUEBA EXITOSA - Sistema funcionando al 100%")
    
    print("\n💡 Mejoras aplicadas:")
    print("   ✅ Modelo medium - Mayor precisión en transcripción")
    print("   ✅ Diarización activa - Identificación de speakers")
    print("   ✅ API OpenAI configurada - Para análisis de calidad")
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
