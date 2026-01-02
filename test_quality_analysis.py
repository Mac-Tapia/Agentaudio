"""
Script de prueba para el agente de análisis de calidad
"""
import sys
from pathlib import Path
import config
from agents.greeting_agent import QualityAgent

print("=" * 60)
print("🔍 PRUEBA DE ANÁLISIS DE CALIDAD")
print("=" * 60)

# Buscar transcripciones existentes
transcription_files = list(config.TRANSCRIPTION_DIR.glob("*_transcription.json"))

if not transcription_files:
    print("\n⚠️  No se encontraron transcripciones en:", config.TRANSCRIPTION_DIR)
    print("   Ejecuta primero: python test_transcription.py")
    sys.exit(0)

# Tomar la primera transcripción
transcription_file = transcription_files[0]
print(f"\n📁 Transcripción seleccionada: {transcription_file.name}")

# Inicializar agente
print("\n🔧 Inicializando agente de calidad...")
print("   - Modo: Basado en reglas (sin IA)")
print("   - Criterios cargados desde JSON")

try:
    agent = QualityAgent(use_ai=False)
    print("   ✅ Agente inicializado correctamente")
    print(f"   - Reglas cargadas: {len(agent.prompt_loader.get_all_rules())}")
except Exception as e:
    print(f"   ❌ Error al inicializar: {e}")
    sys.exit(1)

# Procesar transcripción
print("\n📋 Analizando cumplimiento de criterios...")

try:
    result = agent.process_transcription_file(str(transcription_file))
    
    print("\n✅ Análisis completado!")
    print("\n" + "=" * 60)
    print("📊 RESULTADOS DEL ANÁLISIS")
    print("=" * 60)
    
    # Mostrar análisis de reglas
    rule_analysis = result.get('rule_analysis', {})
    
    print("\n📝 Evaluación por regla:")
    print("-" * 60)
    
    cumple_count = 0
    no_cumple_count = 0
    
    for rule_id, analysis in rule_analysis.items():
        cumple = analysis.get('cumple', False)
        razon = analysis.get('razon', 'N/A')
        score = analysis.get('score', 0)
        
        status = "✅ CUMPLE" if cumple else "❌ NO CUMPLE"
        cumple_count += 1 if cumple else 0
        no_cumple_count += 0 if cumple else 1
        
        print(f"\n{rule_id}:")
        print(f"   Estado: {status}")
        print(f"   Score: {score}/100")
        print(f"   Razón: {razon[:100]}{'...' if len(razon) > 100 else ''}")
    
    # Resumen
    print("\n" + "-" * 60)
    print("📈 Resumen:")
    total_rules = len(rule_analysis)
    print(f"   - Total de reglas evaluadas: {total_rules}")
    print(f"   - Reglas cumplidas: {cumple_count} ({cumple_count/total_rules*100:.1f}%)")
    print(f"   - Reglas no cumplidas: {no_cumple_count} ({no_cumple_count/total_rules*100:.1f}%)")
    
    # Score global
    global_score = result.get('global_score', 0)
    print(f"\n   🎯 Puntuación global: {global_score:.1f}/100")
    
    # Guardar resultado
    output_file = config.GREETING_DIR / f"{transcription_file.stem}_quality_analysis.json"
    agent.save_analysis(result, str(output_file))
    print(f"\n💾 Resultado guardado en:")
    print(f"   {output_file}")
    
    print("\n" + "=" * 60)
    print("✅ Prueba completada exitosamente")
    print("=" * 60)
    
except Exception as e:
    print(f"\n❌ Error durante el análisis: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n💡 Sugerencias:")
print("   - Para análisis con IA, configura OPENAI_API_KEY y usa use_ai=True")
print("   - Ajusta criterios en: prompt/indicaciones_gestion_requerimiento.json")
print("   - Procesa todos los audios: python -c 'from agents.greeting_agent import QualityAgent; QualityAgent(use_ai=False).process_directory()'")
