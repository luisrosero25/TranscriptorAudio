"""
Versión simplificada del procesador de audio sin pydub.
Usa solo ffmpeg para el procesamiento básico.
"""

import os
import tempfile
import subprocess
import json
from typing import List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class SimpleAudioProcessor:
    """Clase simplificada para procesar archivos de audio sin pydub."""
    
    MAX_SEGMENT_SIZE_MB = 20
    SUPPORTED_FORMATS = ['.mp3', '.wav', '.m4a', '.flac']
    
    def __init__(self, max_segment_size_mb: int = MAX_SEGMENT_SIZE_MB):
        """
        Inicializar el procesador de audio.
        
        Args:
            max_segment_size_mb: Tamaño máximo de segmento en MB
        """
        self.max_segment_size_mb = max_segment_size_mb
        self.temp_dir = tempfile.mkdtemp(prefix="transcriptor_audio_")
        logger.info(f"SimpleAudioProcessor inicializado. Directorio temporal: {self.temp_dir}")
    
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
            
            # Usar ffprobe para verificar el archivo
            info = self._get_audio_info_ffprobe(file_path)
            if not info:
                return False
            
            logger.info(f"Archivo válido: {file_path}")
            logger.info(f"Duración: {info.get('duration', 0):.2f} segundos")
            logger.info(f"Sample rate: {info.get('sample_rate', 'N/A')}Hz")
            
            return True
            
        except Exception as e:
            logger.error(f"Error validando archivo de audio: {str(e)}")
            return False
    
    def get_audio_info(self, file_path: str) -> dict:
        """
        Obtener información detallada del archivo de audio usando ffprobe.
        
        Args:
            file_path: Ruta al archivo de audio
            
        Returns:
            Diccionario con información del audio
        """
        try:
            info = self._get_audio_info_ffprobe(file_path)
            if not info:
                return {}
            
            file_size = os.path.getsize(file_path)
            duration = float(info.get('duration', 0))
            
            return {
                'file_path': file_path,
                'file_size_mb': file_size / (1024 * 1024),
                'duration_seconds': duration,
                'duration_formatted': self._format_duration(duration),
                'sample_rate': int(info.get('sample_rate', 0)),
                'channels': int(info.get('channels', 1)),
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
            Lista de rutas a archivos de audio preparados
        """
        try:
            if not self.validate_audio_file(file_path):
                raise ValueError(f"Archivo de audio no válido: {file_path}")
            
            audio_info = self.get_audio_info(file_path)
            
            # Si el archivo es pequeño, solo optimizarlo
            if not audio_info['needs_segmentation']:
                output_path = os.path.join(self.temp_dir, "optimized_audio.wav")
                self._optimize_audio_ffmpeg(file_path, output_path)
                logger.info(f"Audio optimizado guardado en: {output_path}")
                return [output_path]
            
            # Segmentar archivo grande
            segments = self._segment_audio_ffmpeg(file_path, audio_info)
            logger.info(f"Audio segmentado en {len(segments)} partes")
            
            return segments
            
        except Exception as e:
            logger.error(f"Error preparando audio para transcripción: {str(e)}")
            raise
    
    def _get_audio_info_ffprobe(self, file_path: str) -> dict:
        """
        Obtener información del audio usando ffprobe.
        
        Args:
            file_path: Ruta al archivo de audio
            
        Returns:
            Diccionario con información del audio
        """
        try:
            cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                file_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            data = json.loads(result.stdout)
            
            # Buscar el stream de audio
            audio_stream = None
            for stream in data.get('streams', []):
                if stream.get('codec_type') == 'audio':
                    audio_stream = stream
                    break
            
            if not audio_stream:
                logger.error("No se encontró stream de audio")
                return {}
            
            format_info = data.get('format', {})
            
            return {
                'duration': float(format_info.get('duration', 0)),
                'sample_rate': int(audio_stream.get('sample_rate', 0)),
                'channels': int(audio_stream.get('channels', 1)),
                'codec': audio_stream.get('codec_name', 'unknown')
            }
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Error ejecutando ffprobe: {e}")
            return {}
        except json.JSONDecodeError as e:
            logger.error(f"Error parseando salida de ffprobe: {e}")
            return {}
        except Exception as e:
            logger.error(f"Error inesperado en ffprobe: {e}")
            return {}
    
    def _optimize_audio_ffmpeg(self, input_path: str, output_path: str):
        """
        Optimizar audio usando ffmpeg.
        
        Args:
            input_path: Ruta del archivo de entrada
            output_path: Ruta del archivo de salida
        """
        try:
            cmd = [
                'ffmpeg',
                '-i', input_path,
                '-ar', '16000',  # Sample rate optimizado para Whisper
                '-ac', '1',      # Mono
                '-y',            # Sobrescribir si existe
                output_path
            ]
            
            subprocess.run(cmd, capture_output=True, check=True)
            logger.info("Audio optimizado con ffmpeg")
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Error optimizando audio con ffmpeg: {e}")
            raise
    
    def _segment_audio_ffmpeg(self, input_path: str, audio_info: dict) -> List[str]:
        """
        Segmentar audio usando ffmpeg.
        
        Args:
            input_path: Ruta del archivo de entrada
            audio_info: Información del audio
            
        Returns:
            Lista de rutas a segmentos
        """
        segments = []
        
        # Calcular duración por segmento (aproximadamente 15MB por segmento)
        total_duration = audio_info['duration_seconds']
        segment_duration = 600  # 10 minutos por segmento (aproximadamente 15MB)
        
        segment_count = 0
        start_time = 0
        
        while start_time < total_duration:
            end_time = min(start_time + segment_duration, total_duration)
            duration = end_time - start_time
            
            segment_path = os.path.join(self.temp_dir, f"segment_{segment_count:03d}.wav")
            
            try:
                cmd = [
                    'ffmpeg',
                    '-i', input_path,
                    '-ss', str(start_time),
                    '-t', str(duration),
                    '-ar', '16000',
                    '-ac', '1',
                    '-y',
                    segment_path
                ]
                
                subprocess.run(cmd, capture_output=True, check=True)
                segments.append(segment_path)
                
                logger.info(f"Segmento {segment_count}: {start_time:.1f}s - {end_time:.1f}s")
                segment_count += 1
                start_time = end_time
                
            except subprocess.CalledProcessError as e:
                logger.error(f"Error creando segmento {segment_count}: {e}")
                break
        
        return segments
    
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


# Alias para compatibilidad
AudioProcessor = SimpleAudioProcessor
