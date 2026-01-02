"""
Módulo de procesamiento de audio
Incluye funciones para preprocesar audios antes de la transcripción
"""
import numpy as np
from pydub import AudioSegment
from pydub.silence import detect_nonsilent
import librosa
import soundfile as sf
from pathlib import Path
from typing import Tuple, List
import config
from scipy.io import wavfile
from scipy import signal
from pydub.effects import normalize, compress_dynamic_range
import io


class AudioProcessor:
    """Procesador de audio para limpieza y preparación"""
    
    def __init__(self, sample_rate: int = config.SAMPLE_RATE):
        self.sample_rate = sample_rate
        
    def load_audio(self, audio_path: str) -> AudioSegment:
        """
        Carga un archivo de audio en formato AudioSegment
        
        Args:
            audio_path: Ruta al archivo de audio
            
        Returns:
            AudioSegment con el audio cargado
        """
        # Convertir a Path para manejar correctamente rutas con espacios en Windows
        audio_path = Path(audio_path)
        if not audio_path.exists():
            raise FileNotFoundError(f"No se encontró el archivo de audio: {audio_path}")
        
        # Para archivos WAV, usar soundfile que no requiere ffmpeg y soporta MULAW
        # Para archivos WAV, intentar primero con soundfile (más rápido, soporta MULAW)
        if audio_path.suffix.lower() == '.wav':
            try:
                # Leer archivo WAV con soundfile
                audio_data, sample_rate = sf.read(str(audio_path), dtype='int16')
                
                # Si es estéreo, convertir a mono
                if len(audio_data.shape) > 1:
                    audio_data = audio_data.mean(axis=1).astype(np.int16)
                
                # Crear AudioSegment desde raw data
                audio = AudioSegment(
                    audio_data.tobytes(),
                    frame_rate=sample_rate,
                    sample_width=2,  # 16-bit = 2 bytes
                    channels=1
                )
                
                print(f"Audio cargado (soundfile): {len(audio)/1000:.1f}s, {sample_rate}Hz")
                
            except Exception as e:
                # No es un error crítico, solo un formato que soundfile no maneja
                # print(f"Info: soundfile no pudo leer el archivo ({e}), intentando con scipy...")
                try:
                    # Fallback 1: scipy.io.wavfile (no requiere ffmpeg)
                    sample_rate, audio_data = wavfile.read(str(audio_path))
                    
                    # Si es estéreo, convertir a mono
                    if len(audio_data.shape) > 1:
                        audio_data = audio_data.mean(axis=1).astype(np.int16)
                    elif audio_data.dtype != np.int16:
                        # Convertir a int16 si es necesario
                        if audio_data.dtype == np.float32:
                            audio_data = (audio_data * 32767).astype(np.int16)
                        else:
                            audio_data = audio_data.astype(np.int16)

                    audio = AudioSegment(
                        audio_data.tobytes(),
                        frame_rate=sample_rate,
                        sample_width=2,
                        channels=1
                    )
                    print(f"Audio cargado (scipy): {len(audio)/1000:.1f}s, {sample_rate}Hz")
                    
                except Exception as e2:
                    # print(f"Info: scipy no pudo leer el archivo ({e2}), intentando con pydub...")
                    try:
                        # Fallback 2: intentar con pydub (usa ffmpeg/avconv, más robusto)
                        audio = AudioSegment.from_file(str(audio_path))
                        print(f"Audio cargado (pydub): {len(audio)/1000:.1f}s, {audio.frame_rate}Hz")
                    except Exception as e3:
                        print(f"Error fatal al cargar WAV: {e3}")
                        raise e
        else:
            # Para otros formatos, intentar con pydub (requiere ffmpeg)
            audio = AudioSegment.from_file(str(audio_path))
        
        # Convertir a mono si es estéreo (por si acaso)
        if audio.channels > 1:
            audio = audio.set_channels(1)
        
        return audio
    
    def remove_silence(self, audio: AudioSegment, 
                      min_silence_len: int = config.MIN_SILENCE_LEN,
                      silence_thresh: int = config.SILENCE_THRESH) -> Tuple[AudioSegment, float]:
        """
        Elimina segmentos de silencio del audio
        
        Args:
            audio: AudioSegment a procesar
            min_silence_len: Duración mínima de silencio en ms
            silence_thresh: Umbral de silencio en dB
            
        Returns:
            Tuple con (audio_limpio, porcentaje_silencio_removido)
        """
        # Detectar segmentos no silenciosos
        nonsilent_ranges = detect_nonsilent(
            audio,
            min_silence_len=min_silence_len,
            silence_thresh=silence_thresh
        )
        
        if not nonsilent_ranges:
            return audio, 0.0
        
        # Unir segmentos no silenciosos
        cleaned_audio = AudioSegment.empty()
        for start, end in nonsilent_ranges:
            cleaned_audio += audio[start:end]
        
        # Calcular porcentaje de silencio removido
        original_duration = len(audio)
        cleaned_duration = len(cleaned_audio)
        silence_percentage = ((original_duration - cleaned_duration) / original_duration) * 100
        
        return cleaned_audio, silence_percentage
    
    def detect_hold_tones(self, audio: AudioSegment, 
                         freq_range: Tuple[int, int] = config.HOLD_TONE_FREQ_RANGE,
                         duration_threshold: float = 3.0) -> List[Tuple[float, float]]:
        """
        Detecta tonos de espera en el audio usando análisis de frecuencia
        
        Args:
            audio: AudioSegment a analizar
            freq_range: Rango de frecuencias (min, max) en Hz para detectar tonos
            duration_threshold: Duración mínima en segundos para considerar un tono
            
        Returns:
            Lista de tuplas (inicio, fin) en segundos donde se detectaron tonos
        """
        # Convertir a numpy array
        samples = np.array(audio.get_array_of_samples()).astype(np.float32)
        samples = samples / np.max(np.abs(samples))  # Normalizar
        
        # Análisis de frecuencia usando librosa
        hop_length = 512
        n_fft = 2048
        
        # Calcular espectrograma
        D = librosa.stft(samples, n_fft=n_fft, hop_length=hop_length)
        magnitude = np.abs(D)
        
        # Convertir bins de frecuencia
        freqs = librosa.fft_frequencies(sr=audio.frame_rate, n_fft=n_fft)
        
        # Encontrar bins en el rango de frecuencia objetivo
        freq_mask = (freqs >= freq_range[0]) & (freqs <= freq_range[1])
        
        # Energía en el rango de frecuencia objetivo
        target_energy = np.sum(magnitude[freq_mask, :], axis=0)
        total_energy = np.sum(magnitude, axis=0)
        
        # Ratio de energía en frecuencias objetivo
        energy_ratio = np.divide(target_energy, total_energy, 
                                where=total_energy != 0, 
                                out=np.zeros_like(target_energy))
        
        # Detectar segmentos con alta concentración de energía en frecuencias objetivo
        threshold = 0.3  # 30% de energía en frecuencias objetivo
        hold_tone_frames = energy_ratio > threshold
        
        # Convertir frames a tiempo
        times = librosa.frames_to_time(np.arange(len(hold_tone_frames)), 
                                      sr=audio.frame_rate, 
                                      hop_length=hop_length)
        
        # Agrupar frames consecutivos
        hold_tone_segments = []
        in_segment = False
        segment_start = 0
        
        for i, is_tone in enumerate(hold_tone_frames):
            if is_tone and not in_segment:
                segment_start = times[i]
                in_segment = True
            elif not is_tone and in_segment:
                segment_end = times[i]
                if segment_end - segment_start >= duration_threshold:
                    hold_tone_segments.append((segment_start, segment_end))
                in_segment = False
        
        return hold_tone_segments
    
    def remove_hold_tones(self, audio: AudioSegment) -> Tuple[AudioSegment, List[Tuple[float, float]]]:
        """
        Elimina tonos de espera del audio
        
        Args:
            audio: AudioSegment a procesar
            
        Returns:
            Tuple con (audio_limpio, segmentos_removidos)
        """
        hold_tone_segments = self.detect_hold_tones(audio)
        
        if not hold_tone_segments:
            return audio, []
        
        # Crear audio limpio eliminando segmentos de tonos
        cleaned_audio = AudioSegment.empty()
        last_end = 0
        
        for start, end in hold_tone_segments:
            # Agregar audio antes del tono
            start_ms = int(start * 1000)
            end_ms = int(end * 1000)
            cleaned_audio += audio[last_end:start_ms]
            last_end = end_ms
        
        # Agregar audio restante
        cleaned_audio += audio[last_end:]
        
        return cleaned_audio, hold_tone_segments

    def apply_bandpass_filter(self, audio: AudioSegment, 
                             low_cut: int = 300, 
                             high_cut: int = 3400, 
                             order: int = 5) -> AudioSegment:
        """
        Aplica un filtro paso banda para aislar frecuencias de voz humana (300-3400Hz)
        
        Args:
            audio: AudioSegment a procesar
            low_cut: Frecuencia de corte inferior en Hz
            high_cut: Frecuencia de corte superior en Hz
            order: Orden del filtro Butterworth
            
        Returns:
            AudioSegment filtrado
        """
        # Convertir a numpy array
        samples = np.array(audio.get_array_of_samples())
        
        # Crear filtro Butterworth
        nyquist = 0.5 * audio.frame_rate
        low = low_cut / nyquist
        high = high_cut / nyquist
        
        # Asegurar que las frecuencias son válidas para el sample rate
        if high >= 1.0:
            high = 0.99
            
        b, a = signal.butter(order, [low, high], btype='band')
        
        # Aplicar filtro
        filtered_samples = signal.filtfilt(b, a, samples).astype(samples.dtype)
        
        # Reconstruir AudioSegment
        return audio._spawn(filtered_samples.tobytes())

    def apply_dynamic_compression(self, audio: AudioSegment) -> AudioSegment:
        """
        Aplica compresión de rango dinámico para equilibrar volumen
        
        Args:
            audio: AudioSegment a procesar
            
        Returns:
            AudioSegment comprimido
        """
        # Normalizar primero
        audio = normalize(audio)
        
        # Aplicar compresión suave
        # threshold: umbral a partir del cual se comprime (-20dB)
        # ratio: relación de compresión (2.0)
        # attack: tiempo de ataque (5ms)
        # release: tiempo de liberación (50ms)
        compressed = compress_dynamic_range(audio, threshold=-20.0, ratio=2.0, attack=5.0, release=50.0)
        
        return normalize(compressed)
    
    def preprocess_audio(self, audio_path: str, output_path: str = None) -> dict:
        """
        Preprocesa un archivo de audio completo
        
        Args:
            audio_path: Ruta al archivo de audio original
            output_path: Ruta para guardar el audio procesado (opcional)
            
        Returns:
            Diccionario con métricas del procesamiento
        """
        # Cargar audio
        audio = self.load_audio(audio_path)
        original_duration = len(audio) / 1000.0  # en segundos
        
        # Eliminar tonos de espera
        audio, hold_tone_segments = self.remove_hold_tones(audio)
        hold_tone_duration = sum(end - start for start, end in hold_tone_segments)
        
        # Aplicar filtro paso banda (voz humana)
        audio = self.apply_bandpass_filter(audio)
        
        # Eliminar silencios
        audio, silence_percentage = self.remove_silence(audio)
        
        # Compresión dinámica y normalización final
        audio = self.apply_dynamic_compression(audio)
        
        final_duration = len(audio) / 1000.0  # en segundos
        
        # Guardar audio procesado si se especifica ruta
        if output_path:
            audio.export(output_path, format="wav")
        
        # Métricas
        metrics = {
            "original_duration_seconds": original_duration,
            "final_duration_seconds": final_duration,
            "silence_removed_percentage": silence_percentage,
            "hold_tones_detected": len(hold_tone_segments),
            "hold_tone_duration_seconds": hold_tone_duration,
            "total_removed_seconds": original_duration - final_duration,
            "compression_ratio": (1 - final_duration / original_duration) * 100
        }
        
        return metrics
    
    def export_for_whisper(self, audio: AudioSegment, output_path: str):
        """
        Exporta audio en formato óptimo para Whisper
        
        Args:
            audio: AudioSegment a exportar
            output_path: Ruta de salida
        """
        # Whisper funciona mejor con 16kHz mono
        audio = audio.set_frame_rate(self.sample_rate)
        audio = audio.set_channels(1)
        
        # Convertir AudioSegment a numpy array para usar soundfile (no requiere ffmpeg)
        samples = np.array(audio.get_array_of_samples())
        
        # Normalizar a float32 para soundfile
        samples = samples.astype(np.float32) / 32768.0  # Convertir de int16 a float32 [-1, 1]
        
        # Exportar con soundfile (no requiere ffmpeg)
        sf.write(output_path, samples, self.sample_rate, subtype='PCM_16')
        
        print(f"Audio exportado: {output_path}")
