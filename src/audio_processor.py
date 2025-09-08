"""
Módulo para procesamiento y preparación de archivos de audio.

Este módulo se encarga de:
- Validar formatos de archivo MP3
- Convertir a formatos compatibles con Whisper
- Dividir archivos largos en segmentos manejables
- Optimizar calidad de audio para transcripción
"""

import os
import tempfile
from typing import List, Tuple, Optional
from pydub import AudioSegment
import logging

logger = logging.getLogger(__name__)


class AudioProcessor:
    """Clase para procesar archivos de audio para transcripción."""
    
    # Configuraciones por defecto
    MAX_SEGMENT_SIZE_MB = 20  # Tamaño máximo por segmento en MB
    TARGET_SAMPLE_RATE = 16000  # Sample rate optimizado para Whisper
    SUPPORTED_FORMATS = ['.mp3', '.wav', '.m4a', '.flac']
    
    def __init__(self, max_segment_size_mb: int = MAX_SEGMENT_SIZE_MB):
        """
        Inicializar el procesador de audio.
        
        Args:
            max_segment_size_mb: Tamaño máximo de segmento en MB
        """
        self.max_segment_size_mb = max_segment_size_mb
        self.temp_dir = tempfile.mkdtemp(prefix="transcriptor_audio_")
        logger.info(f"AudioProcessor inicializado. Directorio temporal: {self.temp_dir}")
    
    def validate_audio_file(self, file_path: str) -> bool:
        """
        Validar que el archivo de audio sea válido y compatible.
        
        Args:
            file_path: Ruta al archivo de audio
            
        Returns:
            True si el archivo es válido, False en caso contrario
        """
        try:
            # Verificar que el archivo existe
            if not os.path.exists(file_path):
                logger.error(f"Archivo no encontrado: {file_path}")
                return False
            
            # Verificar extensión
            file_extension = os.path.splitext(file_path)[1].lower()
            if file_extension not in self.SUPPORTED_FORMATS:
                logger.error(f"Formato no soportado: {file_extension}")
                return False
            
            # Intentar cargar el archivo para verificar que no está corrupto
            audio = AudioSegment.from_file(file_path)
            
            # Verificar propiedades básicas
            if len(audio) == 0:
                logger.error("El archivo de audio está vacío")
                return False
            
            if audio.frame_rate < 8000:
                logger.warning(f"Sample rate muy bajo: {audio.frame_rate}Hz")
            
            logger.info(f"Archivo válido: {file_path}")
            logger.info(f"Duración: {len(audio)/1000:.2f} segundos")
            logger.info(f"Sample rate: {audio.frame_rate}Hz")
            logger.info(f"Canales: {audio.channels}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error validando archivo de audio: {str(e)}")
            return False
    
    def get_audio_info(self, file_path: str) -> dict:
        """
        Obtener información detallada del archivo de audio.
        
        Args:
            file_path: Ruta al archivo de audio
            
        Returns:
            Diccionario con información del audio
        """
        try:
            audio = AudioSegment.from_file(file_path)
            file_size = os.path.getsize(file_path)
            
            return {
                'file_path': file_path,
                'file_size_mb': file_size / (1024 * 1024),
                'duration_seconds': len(audio) / 1000,
                'duration_formatted': self._format_duration(len(audio) / 1000),
                'sample_rate': audio.frame_rate,
                'channels': audio.channels,
                'format': os.path.splitext(file_path)[1].lower(),
                'needs_segmentation': file_size / (1024 * 1024) > self.max_segment_size_mb
            }
        except Exception as e:
            logger.error(f"Error obteniendo información del audio: {str(e)}")
            return {}
    
    def prepare_audio_for_transcription(self, file_path: str) -> List[str]:
        """
        Preparar archivo de audio para transcripción.
        
        Args:
            file_path: Ruta al archivo de audio original
            
        Returns:
            Lista de rutas a archivos de audio preparados (segmentados si es necesario)
        """
        try:
            if not self.validate_audio_file(file_path):
                raise ValueError(f"Archivo de audio no válido: {file_path}")
            
            audio = AudioSegment.from_file(file_path)
            audio_info = self.get_audio_info(file_path)
            
            # Optimizar audio para Whisper
            optimized_audio = self._optimize_audio_for_whisper(audio)
            
            # Si el archivo es pequeño, no necesita segmentación
            if not audio_info['needs_segmentation']:
                output_path = os.path.join(self.temp_dir, "optimized_audio.wav")
                optimized_audio.export(output_path, format="wav")
                logger.info(f"Audio optimizado guardado en: {output_path}")
                return [output_path]
            
            # Segmentar archivo grande
            segments = self._segment_audio(optimized_audio)
            logger.info(f"Audio segmentado en {len(segments)} partes")
            
            return segments
            
        except Exception as e:
            logger.error(f"Error preparando audio para transcripción: {str(e)}")
            raise
    
    def _optimize_audio_for_whisper(self, audio: AudioSegment) -> AudioSegment:
        """
        Optimizar audio para mejorar la precisión de Whisper.
        
        Args:
            audio: Segmento de audio a optimizar
            
        Returns:
            Audio optimizado
        """
        # Convertir a mono si es estéreo (Whisper funciona mejor con mono)
        if audio.channels > 1:
            audio = audio.set_channels(1)
            logger.info("Audio convertido a mono")
        
        # Ajustar sample rate si es necesario
        if audio.frame_rate != self.TARGET_SAMPLE_RATE:
            audio = audio.set_frame_rate(self.TARGET_SAMPLE_RATE)
            logger.info(f"Sample rate ajustado a {self.TARGET_SAMPLE_RATE}Hz")
        
        # Normalizar volumen para mejorar transcripción
        audio = audio.normalize()
        logger.info("Audio normalizado")
        
        return audio
    
    def _segment_audio(self, audio: AudioSegment) -> List[str]:
        """
        Dividir audio en segmentos de tamaño manejable.
        
        Args:
            audio: Audio a segmentar
            
        Returns:
            Lista de rutas a archivos de segmentos
        """
        segments = []
        
        # Calcular duración por segmento basado en el tamaño máximo
        # Estimación: ~1MB por minuto de audio en formato optimizado
        max_duration_minutes = self.max_segment_size_mb
        max_duration_ms = max_duration_minutes * 60 * 1000
        
        total_duration = len(audio)
        segment_count = 0
        
        for start_ms in range(0, total_duration, max_duration_ms):
            end_ms = min(start_ms + max_duration_ms, total_duration)
            
            # Buscar pausa natural cerca del punto de corte
            actual_end_ms = self._find_natural_break(audio, start_ms, end_ms)
            
            segment = audio[start_ms:actual_end_ms]
            segment_path = os.path.join(self.temp_dir, f"segment_{segment_count:03d}.wav")
            
            segment.export(segment_path, format="wav")
            segments.append(segment_path)
            
            logger.info(f"Segmento {segment_count}: {start_ms/1000:.1f}s - {actual_end_ms/1000:.1f}s")
            segment_count += 1
            
            # Ajustar inicio del siguiente segmento
            start_ms = actual_end_ms
            if start_ms >= total_duration:
                break
        
        return segments
    
    def _find_natural_break(self, audio: AudioSegment, start_ms: int, target_end_ms: int) -> int:
        """
        Buscar una pausa natural en el audio para hacer el corte.
        
        Args:
            audio: Segmento de audio
            start_ms: Tiempo de inicio en ms
            target_end_ms: Tiempo objetivo de fin en ms
            
        Returns:
            Tiempo real de fin optimizado
        """
        # Buscar en una ventana de 10 segundos antes del punto objetivo
        search_window_ms = 10000  # 10 segundos
        search_start = max(start_ms, target_end_ms - search_window_ms)
        
        try:
            # Analizar el audio en la ventana de búsqueda
            search_segment = audio[search_start:target_end_ms]
            
            # Buscar el punto con menor volumen (probable pausa)
            min_volume = float('inf')
            best_break_point = target_end_ms
            
            # Analizar en ventanas de 100ms
            window_size = 100
            for i in range(0, len(search_segment) - window_size, window_size):
                window = search_segment[i:i + window_size]
                volume = window.dBFS
                
                if volume < min_volume:
                    min_volume = volume
                    best_break_point = search_start + i
            
            return best_break_point
            
        except Exception as e:
            logger.warning(f"No se pudo encontrar pausa natural: {str(e)}")
            return target_end_ms
    
    def _format_duration(self, seconds: float) -> str:
        """
        Formatear duración en formato legible.
        
        Args:
            seconds: Duración en segundos
            
        Returns:
            Duración formateada (ej: "05:30")
        """
        minutes = int(seconds // 60)
        seconds = int(seconds % 60)
        return f"{minutes:02d}:{seconds:02d}"
    
    def cleanup(self):
        """Limpiar archivos temporales."""
        try:
            import shutil
            if os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
                logger.info(f"Directorio temporal limpiado: {self.temp_dir}")
        except Exception as e:
            logger.warning(f"Error limpiando directorio temporal: {str(e)}")
    
    def __del__(self):
        """Destructor para limpiar recursos."""
        self.cleanup()
