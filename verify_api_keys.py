"""
Verificación de claves API configuradas
"""
import os
from dotenv import load_dotenv

# Recargar variables de entorno
load_dotenv(override=True)

print("=" * 60)
print("🔑 VERIFICACIÓN DE CLAVES API")
print("=" * 60)

# 1. OpenAI API Key
print("\n1️⃣ OpenAI API Key:")
openai_key = os.getenv("OPENAI_API_KEY", "")
if openai_key and len(openai_key) > 20:
    print(f"   ✅ Configurada: {openai_key[:15]}...{openai_key[-5:]}")
    print(f"   - Longitud: {len(openai_key)} caracteres")
    
    # Probar conexión con OpenAI
    try:
        from openai import OpenAI
        client = OpenAI(api_key=openai_key)
        
        print("\n   🧪 Probando conexión con OpenAI...")
        # Hacer una llamada de prueba simple
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": "Di 'OK' si funciona"}],
            max_tokens=5
        )
        print(f"   ✅ Conexión exitosa!")
        print(f"   - Respuesta: {response.choices[0].message.content}")
    except Exception as e:
        print(f"   ⚠️  Error de conexión: {str(e)[:100]}")
else:
    print("   ❌ No configurada o inválida")

# 2. Hugging Face Token
print("\n2️⃣ Hugging Face Token:")
hf_token = os.getenv("HUGGINGFACE_TOKEN", "")
if hf_token and len(hf_token) > 20:
    print(f"   ✅ Configurado: {hf_token[:10]}...{hf_token[-5:]}")
    print(f"   - Longitud: {len(hf_token)} caracteres")
    
    # Probar acceso a modelo de pyannote
    try:
        from huggingface_hub import HfApi
        api = HfApi()
        
        print("\n   🧪 Probando conexión con Hugging Face...")
        user_info = api.whoami(token=hf_token)
        print(f"   ✅ Autenticado como: {user_info.get('name', 'Usuario')}")
        
        # Verificar acceso al modelo de diarización
        try:
            model_info = api.model_info(
                "pyannote/speaker-diarization-3.1",
                token=hf_token
            )
            print(f"   ✅ Acceso al modelo de diarización: OK")
        except Exception as e:
            if "gated" in str(e).lower() or "access" in str(e).lower():
                print(f"   ⚠️  Modelo encontrado pero requiere aceptar términos:")
                print(f"      👉 https://huggingface.co/pyannote/speaker-diarization-3.1")
            else:
                print(f"   ⚠️  Error: {str(e)[:80]}")
                
    except Exception as e:
        print(f"   ⚠️  Error de conexión: {str(e)[:100]}")
else:
    print("   ❌ No configurado o inválido")

# 3. Configuración de modelos
print("\n3️⃣ Configuración de Modelos:")
whisper_model = os.getenv("WHISPER_MODEL", "tiny")
gpt_model = os.getenv("GPT_MODEL", "")
openai_base = os.getenv("OPENAI_BASE_URL", "")

print(f"   - Whisper: {whisper_model}")
print(f"   - GPT: {gpt_model}")
print(f"   - Base URL: {openai_base}")

# Resumen
print("\n" + "=" * 60)
print("📊 RESUMEN")
print("=" * 60)

has_openai = bool(openai_key and len(openai_key) > 20)
has_hf = bool(hf_token and len(hf_token) > 20)

if has_openai and has_hf:
    print("\n✅ ¡Configuración COMPLETA!")
    print("   - Transcripción con Whisper: ✅")
    print("   - Análisis con GPT: ✅")
    print("   - Diarización de speakers: ✅")
    print("\n🚀 Sistema listo para funcionar al 100%")
    
elif has_openai:
    print("\n⚠️  Configuración PARCIAL")
    print("   - Transcripción con Whisper: ✅")
    print("   - Análisis con GPT: ✅")
    print("   - Diarización de speakers: ❌ (falta HF token)")
    print("\n💡 Agrega HUGGINGFACE_TOKEN para diarización")
    
elif has_hf:
    print("\n⚠️  Configuración PARCIAL")
    print("   - Transcripción con Whisper: ⚠️ (sin API oficial)")
    print("   - Análisis con GPT: ❌")
    print("   - Diarización de speakers: ✅")
    print("\n💡 Agrega OPENAI_API_KEY para análisis completo")
    
else:
    print("\n❌ Configuración INCOMPLETA")
    print("   Configura las claves API en el archivo .env")

print("\n" + "=" * 60)
