"""
Módulo para calcular métricas de transcripción
"""
from typing import Dict, List
import numpy as np


class MetricsCalculator:
    """Calculador de métricas para transcripciones"""
    
    def __init__(self):
        pass
    
    def calculate_speaker_metrics(self, segments: List[Dict]) -> Dict:
        """
        Calcula métricas por speaker
        
        Args:
            segments: Lista de segmentos con información de speaker y texto
                     Formato: [{"speaker": "SPEAKER_00", "text": "...", "start": 0.0, "end": 5.0}, ...]
        
        Returns:
            Diccionario con métricas por speaker
        """
        speaker_stats = {}
        
        for segment in segments:
            speaker = segment.get("speaker", "UNKNOWN")
            text = segment.get("text", "")
            duration = segment.get("end", 0) - segment.get("start", 0)
            
            if speaker not in speaker_stats:
                speaker_stats[speaker] = {
                    "total_duration": 0.0,
                    "word_count": 0,
                    "segment_count": 0,
                    "texts": []
                }
            
            speaker_stats[speaker]["total_duration"] += duration
            speaker_stats[speaker]["word_count"] += len(text.split())
            speaker_stats[speaker]["segment_count"] += 1
            speaker_stats[speaker]["texts"].append(text)
        
        # Calcular porcentajes
        total_duration = sum(stats["total_duration"] for stats in speaker_stats.values())
        
        for speaker in speaker_stats:
            speaker_stats[speaker]["participation_percentage"] = (
                speaker_stats[speaker]["total_duration"] / total_duration * 100
                if total_duration > 0 else 0
            )
            speaker_stats[speaker]["average_words_per_segment"] = (
                speaker_stats[speaker]["word_count"] / speaker_stats[speaker]["segment_count"]
                if speaker_stats[speaker]["segment_count"] > 0 else 0
            )
        
        return speaker_stats
    
    def calculate_transcription_confidence(self, segments: List[Dict]) -> Dict:
        """
        Calcula métricas de confianza de la transcripción
        
        Args:
            segments: Lista de segmentos con información de confianza
        
        Returns:
            Diccionario con métricas de confianza
        """
        if not segments:
            return {
                "average_confidence": 0.0,
                "min_confidence": 0.0,
                "max_confidence": 0.0,
                "confidence_std": 0.0,
                "low_confidence_segments": 0
            }
        
        confidences = [seg.get("confidence", 0.8) for seg in segments]
        
        return {
            "average_confidence": np.mean(confidences),
            "min_confidence": np.min(confidences),
            "max_confidence": np.max(confidences),
            "confidence_std": np.std(confidences),
            "low_confidence_segments": sum(1 for c in confidences if c < 0.7),
            "confidence_distribution": {
                "high (>0.9)": sum(1 for c in confidences if c > 0.9),
                "medium (0.7-0.9)": sum(1 for c in confidences if 0.7 <= c <= 0.9),
                "low (<0.7)": sum(1 for c in confidences if c < 0.7)
            }
        }
    
    def calculate_overall_metrics(self, segments: List[Dict], 
                                  processing_time: float,
                                  audio_duration: float) -> Dict:
        """
        Calcula métricas generales de la transcripción
        
        Args:
            segments: Lista de segmentos transcritos
            processing_time: Tiempo de procesamiento en segundos
            audio_duration: Duración del audio en segundos
        
        Returns:
            Diccionario con métricas generales
        """
        full_text = " ".join(seg.get("text", "") for seg in segments)
        
        return {
            "total_segments": len(segments),
            "total_words": len(full_text.split()),
            "total_characters": len(full_text),
            "audio_duration_seconds": audio_duration,
            "processing_time_seconds": processing_time,
            "processing_speed_ratio": audio_duration / processing_time if processing_time > 0 else 0,
            "words_per_minute": (len(full_text.split()) / audio_duration * 60) if audio_duration > 0 else 0,
            "average_segment_duration": audio_duration / len(segments) if segments else 0
        }
    
    def generate_full_report(self, segments: List[Dict],
                           processing_time: float,
                           audio_duration: float,
                           preprocessing_metrics: Dict = None) -> Dict:
        """
        Genera un reporte completo de métricas
        
        Args:
            segments: Lista de segmentos transcritos
            processing_time: Tiempo de procesamiento
            audio_duration: Duración del audio
            preprocessing_metrics: Métricas de preprocesamiento (opcional)
        
        Returns:
            Diccionario con reporte completo
        """
        report = {
            "overall_metrics": self.calculate_overall_metrics(
                segments, processing_time, audio_duration
            ),
            "speaker_metrics": self.calculate_speaker_metrics(segments),
            "confidence_metrics": self.calculate_transcription_confidence(segments)
        }
        
        if preprocessing_metrics:
            report["preprocessing_metrics"] = preprocessing_metrics
        
        # Calcular score de calidad general
        confidence_avg = report["confidence_metrics"]["average_confidence"]
        low_conf_ratio = (
            report["confidence_metrics"]["low_confidence_segments"] / 
            len(segments) if segments else 0
        )
        
        quality_score = confidence_avg * (1 - low_conf_ratio * 0.3)
        report["quality_score"] = min(100, quality_score * 100)
        
        return report
