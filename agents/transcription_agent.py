"""
Agente de transcripción de audio
Utiliza Whisper para transcripción y pyannote para diarización de speakers
"""
import whisper
import torch
from pyannote.audio import Pipeline
from pathlib import Path
import json
import time
from datetime import datetime
from typing import Dict, List, Optional
import config
from agents.audio_processor import AudioProcessor
from agents.metrics_calculator import MetricsCalculator


class TranscriptionAgent:
    """Agente para transcribir audios con identificación de speakers"""
    
    def __init__(self, 
                 whisper_model: str = config.WHISPER_MODEL,
                 use_gpu: bool = True):
        """
        Inicializa el agente de transcripción
        
        Args:
            whisper_model: Modelo de Whisper a usar (tiny, base, small, medium, large)
            use_gpu: Usar GPU si está disponible
        """
        self.device = "cuda" if use_gpu and torch.cuda.is_available() else "cpu"
        print(f"Usando dispositivo: {self.device}")
        
        # Cargar modelo Whisper
        print(f"Cargando modelo Whisper '{whisper_model}'...")
        self.whisper_model = whisper.load_model(whisper_model, device=self.device)
        
        # Inicializar pipeline de diarización
        self.diarization_pipeline = None
        if config.HUGGINGFACE_TOKEN:
            try:
                print("Cargando pipeline de diarización...")
                self.diarization_pipeline = Pipeline.from_pretrained(
                    "pyannote/speaker-diarization-3.1",
                    use_auth_token=config.HUGGINGFACE_TOKEN
                )
                if self.device == "cuda":
                    self.diarization_pipeline.to(torch.device("cuda"))
            except Exception as e:
                print(f"Advertencia: No se pudo cargar diarización: {e}")
                print("Continuando sin identificación de speakers...")
        
        # Inicializar procesadores
        self.audio_processor = AudioProcessor()
        self.metrics_calculator = MetricsCalculator()
    
    def transcribe_audio(self, audio_path: str, language: str = "es") -> Dict:
        """
        Transcribe un archivo de audio
        
        Args:
            audio_path: Ruta al archivo de audio
            language: Idioma del audio (es, en, etc.)
        
        Returns:
            Diccionario con resultado de transcripción
        """
        print(f"Transcribiendo: {audio_path}")
        
        # Cargar audio usando el procesador robusto (maneja fallos de soundfile)
        try:
            # Usar load_audio del procesador que ya tiene la lógica de fallback
            audio_segment = self.audio_processor.load_audio(str(audio_path))
            
            # Convertir AudioSegment a numpy array float32 para Whisper
            # Whisper espera 16kHz
            if audio_segment.frame_rate != 16000:
                audio_segment = audio_segment.set_frame_rate(16000)
            
            # Asegurar mono
            if audio_segment.channels > 1:
                audio_segment = audio_segment.set_channels(1)
                
            # Obtener samples como array de float32 normalizado [-1, 1]
            import numpy as np
            samples = np.array(audio_segment.get_array_of_samples())
            
            # Normalizar: pydub usa int16 (o lo que sea el sample width), convertir a float32
            if audio_segment.sample_width == 2: # 16 bit
                audio_data = samples.astype(np.float32) / 32768.0
            elif audio_segment.sample_width == 4: # 32 bit
                audio_data = samples.astype(np.float32) / 2147483648.0
            else:
                # Fallback genérico
                audio_data = samples.astype(np.float32) / (2**(8*audio_segment.sample_width - 1))
                
        except Exception as e:
            print(f"Error cargando audio para transcripción: {e}")
            raise e
        
        # Transcribir con Whisper pasando el array directamente
        # Parámetros optimizados para mejor calidad
        result = self.whisper_model.transcribe(
            audio_data,  # Pasar numpy array en lugar de ruta
            language=language,
            task="transcribe",
            verbose=False,
            beam_size=5,  # Búsqueda más amplia
            best_of=5,    # Mejores candidatos
            temperature=(0.0, 0.2, 0.4, 0.6, 0.8, 1.0), # Fallback de temperatura
            condition_on_previous_text=False, # Evitar bucles
            patience=2.0,
            initial_prompt="Conversación telefónica en español entre un agente y un cliente."
        )
        
        return result
    
    def diarize_audio(self, audio_path: str) -> Optional[Dict]:
        """
        Realiza diarización de speakers en el audio
        
        Args:
            audio_path: Ruta al archivo de audio
        
        Returns:
            Diccionario con información de speakers o None si no está disponible
        """
        if not self.diarization_pipeline:
            return None
        
        print("Realizando diarización de speakers...")
        
        try:
            diarization = self.diarization_pipeline(
                audio_path,
                min_speakers=config.MIN_SPEAKERS,
                max_speakers=config.MAX_SPEAKERS
            )
            
            # Convertir a formato utilizable
            speaker_segments = []
            for turn, _, speaker in diarization.itertracks(yield_label=True):
                speaker_segments.append({
                    "start": turn.start,
                    "end": turn.end,
                    "speaker": speaker
                })
            
            return {"segments": speaker_segments}
        
        except Exception as e:
            print(f"Error en diarización: {e}")
            return None
    
    def merge_transcription_with_speakers(self, 
                                         transcription: Dict,
                                         diarization: Optional[Dict]) -> List[Dict]:
        """
        Combina transcripción con información de speakers
        
        Args:
            transcription: Resultado de Whisper
            diarization: Resultado de diarización
        
        Returns:
            Lista de segmentos con speaker asignado
        """
        segments = []
        
        for segment in transcription.get("segments", []):
            seg_start = segment["start"]
            seg_end = segment["end"]
            seg_text = segment["text"].strip()
            
            # Encontrar speaker correspondiente
            speaker = "SPEAKER_UNKNOWN"
            if diarization:
                for diar_seg in diarization["segments"]:
                    # Si hay overlap significativo, asignar speaker
                    overlap_start = max(seg_start, diar_seg["start"])
                    overlap_end = min(seg_end, diar_seg["end"])
                    overlap = overlap_end - overlap_start
                    
                    if overlap > 0:
                        speaker = diar_seg["speaker"]
                        break
            
            segments.append({
                "start": seg_start,
                "end": seg_end,
                "speaker": speaker,
                "text": seg_text,
                "confidence": segment.get("no_speech_prob", 0.0)  # Invertir para confianza
            })
        
        return segments
    
    def process_audio(self, audio_path: str, 
                     preprocess: bool = True,
                     language: str = "es") -> Dict:
        """
        Procesa un archivo de audio completo
        
        Args:
            audio_path: Ruta al archivo de audio
            preprocess: Si se debe preprocesar el audio
            language: Idioma del audio
        
        Returns:
            Diccionario con transcripción completa y métricas
        """
        start_time = time.time()
        audio_path = Path(audio_path)
        
        # Preprocesar audio si se solicita
        preprocessing_metrics = None
        processed_audio_path = audio_path
        
        if preprocess:
            print("Preprocesando audio...")
            temp_path = config.TEMPORAL_DIR / f"temp_{audio_path.name}"
            audio = self.audio_processor.load_audio(str(audio_path))
            original_duration_ms = len(audio) # Guardar duración original
            
            # Eliminar tonos de espera
            audio, hold_tones = self.audio_processor.remove_hold_tones(audio)
            
            # Aplicar filtro paso banda (voz humana)
            audio = self.audio_processor.apply_bandpass_filter(audio)
            
            # Eliminar silencios
            audio, silence_pct = self.audio_processor.remove_silence(audio)
            
            # Compresión dinámica y normalización final
            audio = self.audio_processor.apply_dynamic_compression(audio)
            
            # Exportar para Whisper
            self.audio_processor.export_for_whisper(audio, str(temp_path))
            
            preprocessing_metrics = {
                "silence_removed_percentage": silence_pct,
                "hold_tones_detected": len(hold_tones),
                "original_duration": original_duration_ms / 1000.0,
                "processed_duration": len(audio) / 1000.0
            }
            
            processed_audio_path = temp_path
        
        # Transcribir
        transcription = self.transcribe_audio(str(processed_audio_path), language)
        
        # Diarizar
        diarization = self.diarize_audio(str(processed_audio_path))
        
        # Combinar transcripción con speakers
        segments = self.merge_transcription_with_speakers(transcription, diarization)
        
        # Calcular duración del audio
        audio_duration = transcription.get("duration", 0)
        
        # Calcular tiempo de procesamiento
        processing_time = time.time() - start_time
        
        # Generar métricas
        metrics = self.metrics_calculator.generate_full_report(
            segments,
            processing_time,
            audio_duration,
            preprocessing_metrics
        )
        
        # Limpiar archivo temporal
        if preprocess and processed_audio_path != audio_path:
            processed_audio_path.unlink(missing_ok=True)
        
        # Construir resultado
        result = {
            "audio_file": str(audio_path.name),
            "timestamp": datetime.now().isoformat(),
            "language": language,
            "full_text": transcription.get("text", ""),
            "segments": segments,
            "metrics": metrics,
            "model_info": {
                "whisper_model": config.WHISPER_MODEL,
                "device": self.device,
                "diarization_enabled": diarization is not None
            }
        }
        
        return result
    
    def save_transcription(self, result: Dict, output_path: str):
        """
        Guarda el resultado de transcripción en archivo JSON
        
        Args:
            result: Diccionario con resultado de transcripción
            output_path: Ruta del archivo de salida
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        print(f"Transcripción guardada en: {output_path}")
    
    def process_directory(self, audio_dir: str = None, 
                         output_dir: str = None,
                         preprocess: bool = True) -> List[Dict]:
        """
        Procesa todos los audios en un directorio
        
        Args:
            audio_dir: Directorio con audios (por defecto config.AUDIO_DIR)
            output_dir: Directorio de salida (por defecto config.TRANSCRIPTION_DIR)
            preprocess: Si se debe preprocesar los audios
        
        Returns:
            Lista de resultados de transcripción
        """
        audio_dir = Path(audio_dir or config.AUDIO_DIR)
        output_dir = Path(output_dir or config.TRANSCRIPTION_DIR)
        
        # Buscar archivos de audio
        audio_extensions = ['.wav', '.mp3', '.m4a', '.flac', '.ogg']
        audio_files = []
        for ext in audio_extensions:
            audio_files.extend(audio_dir.glob(f"*{ext}"))
        
        if not audio_files:
            print(f"No se encontraron archivos de audio en {audio_dir}")
            return []
        
        print(f"Encontrados {len(audio_files)} archivos de audio")
        
        results = []
        for i, audio_file in enumerate(audio_files, 1):
            print(f"\n{'='*60}")
            print(f"Procesando {i}/{len(audio_files)}: {audio_file.name}")
            print(f"{'='*60}")
            
            try:
                # Procesar audio
                result = self.process_audio(str(audio_file), preprocess=preprocess)
               
                # Guardar resultado
                output_file = output_dir / f"{audio_file.stem}_transcription.json"
                print(f"Guardando transcripción: {output_file}")
                self.save_transcription(result, str(output_file))
                
                results.append(result)
                
                print(f"Completado: {audio_file.name}")
                print(f"  - Calidad: {result['metrics']['quality_score']:.1f}%")
                print(f"  - Speakers: {len(result['metrics']['speaker_metrics'])}")
                print(f"  - Duracion: {result['metrics']['overall_metrics']['audio_duration_seconds']:.1f}s")
                
            except Exception as e:
                print(f"Error procesando {audio_file.name}: {e}")
                import traceback
                traceback.print_exc()
        
        print(f"\n{'='*60}")
        print(f"Procesamiento completado: {len(results)}/{len(audio_files)} exitosos")
        print(f"{'='*60}")
        
        return results


if __name__ == "__main__":
    # Ejemplo de uso
    agent = TranscriptionAgent()
    results = agent.process_directory()
