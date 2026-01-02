"""
Agente de calidad y cumplimiento  con LangChain
Analiza si el asesor cumple con las reglas definidas en el JSON de criterios
"""
import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
from pydantic import BaseModel, Field
import config
from agents.prompt_loader import PromptLoader

# Importar LangChain
try:
    from langchain_openai import ChatOpenAI
    from langchain.prompts import PromptTemplate
    from langchain.output_parsers import PydanticOutputParser
    from langchain.schema import HumanMessage, SystemMessage
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    print("Advertencia: LangChain no disponible. Usando implementación básica.")

# Fallback a OpenAI directo si LangChain no está disponible
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False


# Modelos Pydantic para structured output
class RuleAnalysis(BaseModel):
    """Análisis de una regla individual"""
    cumple: bool = Field(description="Si la regla se cumple o no")
    razon: str = Field(description="Explicación breve y concisa del resultado")
    evidencia: str = Field(description="Cita textual o referencia de la transcripción")
    score: int = Field(ge=0, le=100, description="Puntuación de 0 a 100")


class QualityAnalysisOutput(BaseModel):
    """Estructura completa del análisis de calidad"""
    rule_analysis: Dict[str, RuleAnalysis] = Field(
        description="Análisis de cada regla, con el ID de la regla como clave"
    )


class QualityAgent:
    """Agente para analizar calidad y cumplimiento de criterios usando LangChain"""
    
    def __init__(self, 
                 criteria_path: str = None,
                 use_ai: bool = True):
        """
        Inicializa el agente de calidad
        
        Args:
            criteria_path: Ruta al archivo JSON de criterios
            use_ai: Usar LLM para análisis inteligente
        """
        # Cargar criterios
        criteria_path = criteria_path or str(config.CRITERIOS_JSON)
        self.prompt_loader = PromptLoader(criteria_path)
        
        # Cargar prompts
        self.prompts = self._load_prompts()
        
        # Configurar LLM
        self.use_ai = use_ai and (LANGCHAIN_AVAILABLE or OPENAI_AVAILABLE) and config.OPENAI_API_KEY
        
        if self.use_ai:
            if LANGCHAIN_AVAILABLE:
                # Usar LangChain (preferido)
                self.llm = ChatOpenAI(
                    model=config.GPT_MODEL,
                    temperature=0.1,
                    openai_api_key=config.OPENAI_API_KEY,
                    openai_api_base=config.OPENAI_BASE_URL
                )
                self.use_langchain = True
                print(f"Agente configurado con LangChain")
                print(f"   - Modelo: {config.GPT_MODEL}")
                print(f"   - Base URL: {config.OPENAI_BASE_URL}")
                self._test_llm_connection()
            else:
                # Fallback a OpenAI directo
                self.client = OpenAI(
                    api_key=config.OPENAI_API_KEY,
                    base_url=config.OPENAI_BASE_URL
                )
                self.use_langchain = False
                print(f"Agente configurado con OpenAI directo")
                print(f"   - Modelo: {config.GPT_MODEL}")
                print(f"   - Base URL: {config.OPENAI_BASE_URL}")
                self._test_llm_connection()
        else:
            self.llm = None
            self.client = None
            self.use_langchain = False
            print("Usando analisis basado en reglas (sin IA)")
            if not LANGCHAIN_AVAILABLE and not OPENAI_AVAILABLE:
                print("   Razon: LangChain/OpenAI no estan instalados")
            elif not config.OPENAI_API_KEY:
                print("   Razon: OPENAI_API_KEY no configurada")
            
    def _test_llm_connection(self):
        """Prueba la conexion con el LLM"""
        try:
            print("   Probando conexion con LLM...", end=" ")
            if self.use_langchain:
                response = self.llm.invoke("Test")
                print("Conexion exitosa (LangChain)")
            else:
                response = self.client.chat.completions.create(
                    model=config.GPT_MODEL,
                    messages=[
                        {"role": "system", "content": "Responde con 'OK'"},
                        {"role": "user", "content": "Test"}
                    ],
                    temperature=0.1,
                    max_tokens=5
                )
                print("Conexion exitosa (OpenAI)")
        except Exception as e:
            print(f"Error: {str(e)[:50]}")
            print("   El analisis continuara pero puede fallar")
    
    def _load_prompts(self) -> Dict[str, str]:
        """Carga los prompts desde el archivo de configuración"""
        try:
            with open(config.QUALITY_PROMPTS_JSON, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error cargando prompts: {e}. Usando defaults.")
            return {
                "system_prompt": "Eres un experto auditor de calidad en servicio al cliente. Sé estricto y objetivo. Responde SOLO con JSON válido.",
                "user_prompt_template": "Analiza la siguiente transcripción: {transcription_text}\n\nReglas: {rules_text}"
            }
    
    def analyze_all_rules_batch_langchain(self, transcription_text: str, rules: Dict[str, str]) -> Dict[str, Dict]:
        """
        Analiza todas las reglas usando LangChain con structured output
        
        Args:
            transcription_text: Texto completo de la transcripción
            rules: Diccionario con todas las reglas {rule_id: rule_description}
        
        Returns:
            Diccionario con análisis de cumplimiento por regla
        """
        if not self.use_ai or not self.use_langchain:
            return {rule_id: {"cumple": False, "razon": "LangChain no disponible", "score": 0, "evidencia": ""} 
                    for rule_id in rules.keys()}
        
        # Construir lista de reglas para el prompt
        rules_text = "\n\n".join([f"**{rule_id}**:\n{desc}" for rule_id, desc in rules.items()])
        
        # Crear parser de Pydantic
        parser = PydanticOutputParser(pydantic_object=QualityAnalysisOutput)
        
        # Crear prompt template
        prompt_template = PromptTemplate(
            template=self.prompts["user_prompt_template"] + "\n\n{format_instructions}",
            input_variables=["transcription_text", "rules_text"],
            partial_variables={"format_instructions": parser.get_format_instructions()}
        )
        
        try:
            print(f"   Llamando al LLM con LangChain ({config.GPT_MODEL})...", end=" ")
            
            # Formatear prompt
            formatted_prompt = prompt_template.format(
                transcription_text=transcription_text[:15000],
                rules_text=rules_text
            )
            
            # Llamar al LLM
            messages = [
                SystemMessage(content=self.prompts["system_prompt"]),
                HumanMessage(content=formatted_prompt)
            ]
            
            response = self.llm.invoke(messages)
            
            print(f"Respuesta recibida")
            
            # Parsear con Pydantic
            try:
                parsed_output = parser.parse(response.content)
                analysis = {rule_id: analysis.dict() for rule_id, analysis in parsed_output.rule_analysis.items()}
            except Exception as parse_error:
                print(f"\n   Error parseando con Pydantic, intentando JSON manual...")
                # Fallback a parsing manual
                content = response.content
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()
                
                parsed_json = json.loads(content)
                if "rule_analysis" in parsed_json:
                    analysis = parsed_json["rule_analysis"]
                else:
                    analysis = parsed_json
            
            # Asegurar que todas las reglas estén presentes
            for rule_id in rules.keys():
                if rule_id not in analysis:
                    analysis[rule_id] = {
                        "cumple": False,
                        "razon": "No evaluada por la IA",
                        "score": 0,
                        "evidencia": ""
                    }
            
            return analysis
        
        except Exception as e:
            print(f"\n   Error analizando con LangChain: {e}")
            print(f"   Verifica que LM Studio este ejecutandose en {config.OPENAI_BASE_URL}")
            # Fallback: retornar estructura básica
            return {rule_id: {"cumple": False, "razon": f"Error de análisis: {str(e)}", "score": 0, "evidencia": ""} 
                    for rule_id in rules.keys()}
    
    def analyze_all_rules_batch(self, transcription_text: str, rules: Dict[str, str]) -> Dict[str, Dict]:
        """
        Analiza el cumplimiento de todas las reglas en una sola llamada a la IA
        (Método de compatibilidad que usa LangChain si está disponible)
        
        Args:
            transcription_text: Texto completo de la transcripción
            rules: Diccionario con todas las reglas {rule_id: rule_description}
        
        Returns:
            Diccionario con análisis de cumplimiento por regla
        """
        if self.use_langchain:
            return self.analyze_all_rules_batch_langchain(transcription_text, rules)
        
        # Fallback a implementación original con OpenAI directo
        if not self.use_ai:
            return {rule_id: {"cumple": False, "razon": "IA no disponible", "score": 0, "evidencia": ""} 
                    for rule_id in rules.keys()}
        
        # Construir lista de reglas para el prompt
        rules_text = "\n\n".join([f"**{rule_id}**:\n{desc}" for rule_id, desc in rules.items()])
        
        # Usar template del archivo de configuración
        prompt = self.prompts["user_prompt_template"].format(
            transcription_text=transcription_text[:15000],
            rules_text=rules_text
        )

        try:
            print(f"   Llamando al LLM ({config.GPT_MODEL})...", end=" ")
            response = self.client.chat.completions.create(
                model=config.GPT_MODEL,
                messages=[
                    {"role": "system", "content": self.prompts["system_prompt"]},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1
            )
            
            # Mostrar tokens usados si esta disponible
            if hasattr(response, 'usage') and response.usage:
                print(f"Respuesta recibida ({response.usage.total_tokens} tokens)")
            else:
                print(f"Respuesta recibida")
            
            # Parsear respuesta
            content = response.choices[0].message.content
            
            # Intentar extraer JSON si viene con markdown
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            analysis = json.loads(content)
            
            # Asegurar que todas las reglas estén presentes
            for rule_id in rules.keys():
                if rule_id not in analysis:
                    analysis[rule_id] = {
                        "cumple": False,
                        "razon": "No evaluada por la IA",
                        "score": 0,
                        "evidencia": ""
                    }
            
            return analysis
        
        except Exception as e:
            print(f"\n   Error analizando reglas en batch: {e}")
            print(f"   Verifica que LM Studio este ejecutandose en {config.OPENAI_BASE_URL}")
            # Fallback: retornar estructura básica para todas las reglas
            return {rule_id: {"cumple": False, "razon": f"Error de análisis: {str(e)}", "score": 0, "evidencia": ""} 
                    for rule_id in rules.keys()}

    def analyze_transcription(self, transcription_data: Dict) -> Dict:
        """
        Analiza una transcripción completa evaluando todas las reglas
        
        Args:
            transcription_data: Datos de transcripción (del TranscriptionAgent)
        
        Returns:
            Diccionario con análisis completo
        """
        full_text = transcription_data.get("full_text", "")
        if not full_text:
            # Intentar reconstruir desde segmentos si no hay full_text
            segments = transcription_data.get("segments", [])
            full_text = " ".join([s.get("text", "") for s in segments])
        
        all_rules = self.prompt_loader.get_all_rules()
        weights = self.prompt_loader.get_weights()
        
        # Filtrar solo las reglas evaluables (que empiezan con R y tienen peso)
        evaluable_rules = {
            rule_id: rule_desc 
            for rule_id, rule_desc in all_rules.items() 
            if rule_id.startswith("R") and not rule_id.endswith("_nota_caso_interrupcion_cliente")
        }
        
        print(f"\nEvaluando {len(evaluable_rules)} reglas en una sola llamada al LLM...")
        
        # Evaluar todas las reglas en batch (una sola llamada al LLM)
        rule_results = self.analyze_all_rules_batch(full_text, evaluable_rules)
        print(f"   Analisis completado")
        
        # Calcular score ponderado
        total_score = 0
        total_weight = 0
        
        for rule_id, analysis in rule_results.items():
            weight = weights.get(rule_id, 0)
            score = analysis.get("score", 0)
            
            total_score += (score * weight)
            total_weight += weight

        # Normalizar score final a 0-100
        final_score = total_score if total_weight > 0 else 0
        
        # Construir resultado
        result = {
            "audio_file": transcription_data.get("audio_file", "unknown"),
            "timestamp": datetime.now().isoformat(),
            "criteria_version": self.prompt_loader.get_version(),
            "rule_analysis": rule_results,
            "global_score": round(final_score, 2),
            "compliance": {
                "global_result": "CUMPLE" if final_score >= 80 else "NO CUMPLE",
                "score": round(final_score, 2)
            }
        }
        
        return result
    
    def save_analysis(self, result: Dict, output_path: str):
        """
        Guarda el análisis en archivo JSON
        
        Args:
            result: Diccionario con resultado de análisis
            output_path: Ruta del archivo de salida
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        print(f"Análisis guardado en: {output_path}")
    
    def process_transcription_file(self, transcription_path: str, 
                                   output_path: str = None) -> Dict:
        """
        Procesa un archivo de transcripción
        
        Args:
            transcription_path: Ruta al archivo JSON de transcripción
            output_path: Ruta de salida (opcional)
        
        Returns:
            Diccionario con análisis
        """
        # Cargar transcripción
        with open(transcription_path, 'r', encoding='utf-8') as f:
            transcription_data = json.load(f)
        
        # Analizar
        result = self.analyze_transcription(transcription_data)
        
        # Guardar si se especifica ruta
        if output_path:
            self.save_analysis(result, output_path)
        
        return result
    
    def process_directory(self, transcription_dir: str = None,
                         output_dir: str = None) -> List[Dict]:
        """
        Procesa todos los archivos de transcripción en un directorio
        
        Args:
            transcription_dir: Directorio con transcripciones
            output_dir: Directorio de salida
        """
        transcription_dir = Path(transcription_dir or config.TRANSCRIPTION_DIR)
        output_dir = Path(output_dir or config.GREETING_DIR)
        
        # Buscar archivos de transcripción
        transcription_files = list(transcription_dir.glob("*_transcription.json"))
        
        if not transcription_files:
            print(f"No se encontraron archivos de transcripción en {transcription_dir}")
            return []
        
        print(f"Encontrados {len(transcription_files)} archivos de transcripción")
        
        results = []
        for i, trans_file in enumerate(transcription_files, 1):
            print(f"\n{'='*60}")
            print(f"Analizando {i}/{len(transcription_files)}: {trans_file.name}")
            print(f"{'='*60}")
            
            try:
                # Procesar transcripción
                output_file = output_dir / f"{trans_file.stem}_quality_analysis.json"
                result = self.process_transcription_file(str(trans_file), str(output_file))
                
                results.append(result)
                
                print(f"Completado: {trans_file.name}")
                print(f"  - Score Global: {result['global_score']}/100")
                
            except Exception as e:
                print(f"Error analizando {trans_file.name}: {e}")
                import traceback
                traceback.print_exc()
        
        print(f"\n{'='*60}")
        print(f"Analisis completado: {len(results)}/{len(transcription_files)} exitosos")
        print(f"{'='*60}")
        
        return results

# Alias para compatibilidad hacia atrás
GreetingAgent = QualityAgent

if __name__ == "__main__":
    # Ejemplo de uso
    agent = QualityAgent()
    results = agent.process_directory()
