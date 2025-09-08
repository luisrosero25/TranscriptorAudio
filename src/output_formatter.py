"""
Módulo para formatear y exportar resultados de transcripción.

Este módulo se encarga de:
- Estructurar transcripción por hablante
- Añadir timestamps
- Exportar en múltiples formatos
- Generar resúmenes
"""

import os
import json
import csv
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)


class OutputFormatter:
    """Clase para formatear y exportar resultados de transcripción."""
    
    def __init__(self, output_dir: str = "./output"):
        """
        Inicializar el formateador de salida.
        
        Args:
            output_dir: Directorio de salida
        """
        self.output_dir = output_dir
        self.ensure_output_directory()
        logger.info(f"OutputFormatter inicializado. Directorio: {output_dir}")
    
    def ensure_output_directory(self):
        """Crear directorio de salida si no existe."""
        os.makedirs(self.output_dir, exist_ok=True)
    
    def export_transcription(self, transcription_result: Dict[str, Any], 
                           output_name: str,
                           formats: List[str] = None) -> Dict[str, str]:
        """
        Exportar transcripción en múltiples formatos.
        
        Args:
            transcription_result: Resultado de transcripción con detección de hablantes
            output_name: Nombre base para los archivos de salida
            formats: Lista de formatos a generar ['txt', 'json', 'csv']
            
        Returns:
            Diccionario con rutas de archivos generados
        """
        if formats is None:
            formats = ['txt', 'json', 'csv']
        
        exported_files = {}
        
        try:
            # Limpiar nombre de archivo
            clean_name = self._clean_filename(output_name)
            
            # Generar timestamp para los archivos
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            base_filename = f"{clean_name}_{timestamp}"
            
            logger.info(f"Exportando transcripción: {base_filename}")
            
            # Exportar en formato TXT
            if 'txt' in formats:
                txt_path = self._export_txt(transcription_result, base_filename)
                exported_files['txt'] = txt_path
            
            # Exportar en formato JSON
            if 'json' in formats:
                json_path = self._export_json(transcription_result, base_filename)
                exported_files['json'] = json_path
            
            # Exportar en formato CSV
            if 'csv' in formats:
                csv_path = self._export_csv(transcription_result, base_filename)
                exported_files['csv'] = csv_path
            
            # Generar resumen
            if 'summary' in formats:
                summary_path = self._export_summary(transcription_result, base_filename)
                exported_files['summary'] = summary_path
            
            logger.info(f"Exportación completada. {len(exported_files)} archivos generados")
            return exported_files
            
        except Exception as e:
            logger.error(f"Error exportando transcripción: {str(e)}")
            raise
    
    def _export_txt(self, result: Dict[str, Any], base_filename: str) -> str:
        """
        Exportar transcripción en formato TXT legible.
        
        Args:
            result: Resultado de transcripción
            base_filename: Nombre base del archivo
            
        Returns:
            Ruta del archivo TXT generado
        """
        txt_path = os.path.join(self.output_dir, f"{base_filename}.txt")
        
        try:
            with open(txt_path, 'w', encoding='utf-8') as f:
                # Cabecera del archivo
                f.write("=" * 80 + "\n")
                f.write("TRANSCRIPCIÓN DE AUDIO CON DETECCIÓN DE HABLANTES\n")
                f.write("=" * 80 + "\n\n")
                
                # Metadatos
                self._write_metadata_txt(f, result)
                
                # Estadísticas de hablantes
                self._write_speaker_stats_txt(f, result)
                
                # Transcripción por conversación
                f.write("\n" + "=" * 50 + "\n")
                f.write("TRANSCRIPCIÓN COMPLETA\n")
                f.write("=" * 50 + "\n\n")
                
                self._write_conversation_txt(f, result)
                
                # Transcripción por hablante
                f.write("\n" + "=" * 50 + "\n")
                f.write("TRANSCRIPCIÓN POR HABLANTE\n")
                f.write("=" * 50 + "\n\n")
                
                self._write_by_speaker_txt(f, result)
            
            logger.info(f"Archivo TXT generado: {txt_path}")
            return txt_path
            
        except Exception as e:
            logger.error(f"Error generando archivo TXT: {str(e)}")
            raise
    
    def _export_json(self, result: Dict[str, Any], base_filename: str) -> str:
        """
        Exportar transcripción en formato JSON estructurado.
        
        Args:
            result: Resultado de transcripción
            base_filename: Nombre base del archivo
            
        Returns:
            Ruta del archivo JSON generado
        """
        json_path = os.path.join(self.output_dir, f"{base_filename}.json")
        
        try:
            # Preparar datos para JSON
            json_data = {
                'metadata': self._extract_metadata(result),
                'transcription': {
                    'full_text': result.get('text', ''),
                    'language': result.get('language', 'unknown'),
                    'total_duration': result.get('total_duration', 0),
                    'speakers_detected': result.get('speaker_detection', {}).get('speakers_detected', 1)
                },
                'speakers': result.get('speaker_detection', {}).get('speaker_stats', {}),
                'conversation': result.get('conversation', []),
                'segments': result.get('segments', []),
                'text_by_speaker': result.get('text_by_speaker', {}),
                'export_info': {
                    'exported_at': datetime.now().isoformat(),
                    'format_version': '1.0',
                    'generator': 'TranscriptorAudio'
                }
            }
            
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Archivo JSON generado: {json_path}")
            return json_path
            
        except Exception as e:
            logger.error(f"Error generando archivo JSON: {str(e)}")
            raise
    
    def _export_csv(self, result: Dict[str, Any], base_filename: str) -> str:
        """
        Exportar transcripción en formato CSV para análisis.
        
        Args:
            result: Resultado de transcripción
            base_filename: Nombre base del archivo
            
        Returns:
            Ruta del archivo CSV generado
        """
        csv_path = os.path.join(self.output_dir, f"{base_filename}.csv")
        
        try:
            segments = result.get('segments', [])
            
            # Preparar datos para CSV
            csv_data = []
            for i, segment in enumerate(segments):
                row = {
                    'segment_id': i + 1,
                    'speaker': segment.get('speaker_label', 'HABLANTE_1'),
                    'start_time': segment.get('start', 0),
                    'end_time': segment.get('end', 0),
                    'duration': segment.get('end', 0) - segment.get('start', 0),
                    'start_formatted': self._format_timestamp(segment.get('start', 0)),
                    'end_formatted': self._format_timestamp(segment.get('end', 0)),
                    'text': segment.get('text', '').strip(),
                    'word_count': len(segment.get('text', '').split()),
                    'no_speech_prob': segment.get('no_speech_prob', 0),
                    'temperature': segment.get('temperature', 0)
                }
                csv_data.append(row)
            
            # Crear DataFrame y guardar
            df = pd.DataFrame(csv_data)
            df.to_csv(csv_path, index=False, encoding='utf-8')
            
            logger.info(f"Archivo CSV generado: {csv_path}")
            return csv_path
            
        except Exception as e:
            logger.error(f"Error generando archivo CSV: {str(e)}")
            raise
    
    def _export_summary(self, result: Dict[str, Any], base_filename: str) -> str:
        """
        Exportar resumen ejecutivo de la transcripción.
        
        Args:
            result: Resultado de transcripción
            base_filename: Nombre base del archivo
            
        Returns:
            Ruta del archivo de resumen generado
        """
        summary_path = os.path.join(self.output_dir, f"{base_filename}_resumen.txt")
        
        try:
            with open(summary_path, 'w', encoding='utf-8') as f:
                f.write("RESUMEN EJECUTIVO - TRANSCRIPCIÓN DE AUDIO\n")
                f.write("=" * 50 + "\n\n")
                
                # Información general
                metadata = self._extract_metadata(result)
                f.write(f"Archivo: {metadata.get('source_file', 'N/A')}\n")
                f.write(f"Fecha de procesamiento: {metadata.get('processed_date', 'N/A')}\n")
                f.write(f"Duración total: {metadata.get('duration_formatted', 'N/A')}\n")
                f.write(f"Idioma detectado: {result.get('language', 'N/A')}\n\n")
                
                # Estadísticas de hablantes
                speaker_stats = result.get('speaker_detection', {}).get('speaker_stats', {})
                f.write(f"Hablantes detectados: {len(speaker_stats)}\n\n")
                
                for speaker, stats in speaker_stats.items():
                    f.write(f"{speaker}:\n")
                    f.write(f"  - Tiempo de habla: {self._format_duration(stats['total_duration'])}\n")
                    f.write(f"  - Porcentaje: {stats['duration_percentage']:.1f}%\n")
                    f.write(f"  - Intervenciones: {stats['segment_count']}\n")
                    f.write(f"  - Palabras por minuto: {stats['words_per_minute']:.0f}\n\n")
                
                # Estadísticas generales
                total_words = sum(len(seg.get('text', '').split()) for seg in result.get('segments', []))
                total_duration_min = result.get('total_duration', 0) / 60
                
                f.write("ESTADÍSTICAS GENERALES:\n")
                f.write(f"  - Total de palabras: {total_words:,}\n")
                f.write(f"  - Palabras por minuto promedio: {total_words / total_duration_min:.0f}\n" if total_duration_min > 0 else "")
                f.write(f"  - Total de segmentos: {len(result.get('segments', []))}\n")
                f.write(f"  - Duración promedio por segmento: {result.get('total_duration', 0) / len(result.get('segments', [1])):.1f}s\n" if result.get('segments') else "")
            
            logger.info(f"Resumen generado: {summary_path}")
            return summary_path
            
        except Exception as e:
            logger.error(f"Error generando resumen: {str(e)}")
            raise
    
    def _write_metadata_txt(self, file, result: Dict[str, Any]):
        """Escribir metadatos en archivo TXT."""
        metadata = self._extract_metadata(result)
        
        file.write("INFORMACIÓN DEL ARCHIVO:\n")
        file.write("-" * 30 + "\n")
        file.write(f"Archivo original: {metadata.get('source_file', 'N/A')}\n")
        file.write(f"Fecha de procesamiento: {metadata.get('processed_date', 'N/A')}\n")
        file.write(f"Duración: {metadata.get('duration_formatted', 'N/A')}\n")
        file.write(f"Idioma detectado: {result.get('language', 'N/A')}\n")
        file.write(f"Hablantes detectados: {result.get('speaker_detection', {}).get('speakers_detected', 1)}\n\n")
    
    def _write_speaker_stats_txt(self, file, result: Dict[str, Any]):
        """Escribir estadísticas de hablantes en archivo TXT."""
        speaker_stats = result.get('speaker_detection', {}).get('speaker_stats', {})
        
        if not speaker_stats:
            return
        
        file.write("ESTADÍSTICAS DE HABLANTES:\n")
        file.write("-" * 30 + "\n")
        
        for speaker, stats in speaker_stats.items():
            file.write(f"{speaker}:\n")
            file.write(f"  Tiempo total: {self._format_duration(stats['total_duration'])}\n")
            file.write(f"  Porcentaje: {stats['duration_percentage']:.1f}%\n")
            file.write(f"  Intervenciones: {stats['segment_count']}\n")
            file.write(f"  Palabras por minuto: {stats['words_per_minute']:.0f}\n")
            file.write(f"  Duración promedio por intervención: {stats['avg_segment_duration']:.1f}s\n\n")
    
    def _write_conversation_txt(self, file, result: Dict[str, Any]):
        """Escribir conversación en formato cronológico."""
        conversation = result.get('conversation', [])
        
        if not conversation:
            # Fallback: usar segmentos directamente
            segments = result.get('segments', [])
            for segment in segments:
                speaker = segment.get('speaker_label', 'HABLANTE_1')
                start_time = self._format_timestamp(segment.get('start', 0))
                text = segment.get('text', '').strip()
                if text:
                    file.write(f"[{speaker}] ({start_time}): {text}\n\n")
            return
        
        for turn in conversation:
            speaker = turn['speaker']
            start_time = self._format_timestamp(turn['start_time'])
            text = turn['text'].strip()
            
            if text:
                file.write(f"[{speaker}] ({start_time}): {text}\n\n")
    
    def _write_by_speaker_txt(self, file, result: Dict[str, Any]):
        """Escribir transcripción agrupada por hablante."""
        text_by_speaker = result.get('text_by_speaker', {})
        
        for speaker, text in text_by_speaker.items():
            if text.strip():
                file.write(f"{speaker}:\n")
                file.write("-" * len(speaker) + "\n")
                file.write(f"{text.strip()}\n\n")
    
    def _extract_metadata(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Extraer metadatos del resultado."""
        source_files = result.get('source_files', [])
        source_file = source_files[0] if source_files else result.get('file_path', 'N/A')
        
        if isinstance(source_file, str):
            source_file = os.path.basename(source_file)
        
        total_duration = result.get('total_duration', 0)
        
        return {
            'source_file': source_file,
            'processed_date': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'duration_seconds': total_duration,
            'duration_formatted': self._format_duration(total_duration),
            'language': result.get('language', 'unknown'),
            'speakers_count': result.get('speaker_detection', {}).get('speakers_detected', 1)
        }
    
    def _format_timestamp(self, seconds: float) -> str:
        """
        Formatear timestamp en formato MM:SS.
        
        Args:
            seconds: Tiempo en segundos
            
        Returns:
            Timestamp formateado
        """
        try:
            td = timedelta(seconds=seconds)
            hours = int(td.total_seconds() // 3600)
            minutes = int((td.total_seconds() % 3600) // 60)
            secs = int(td.total_seconds() % 60)
            
            if hours > 0:
                return f"{hours:02d}:{minutes:02d}:{secs:02d}"
            else:
                return f"{minutes:02d}:{secs:02d}"
        except:
            return "00:00"
    
    def _format_duration(self, seconds: float) -> str:
        """
        Formatear duración en formato legible.
        
        Args:
            seconds: Duración en segundos
            
        Returns:
            Duración formateada
        """
        try:
            hours = int(seconds // 3600)
            minutes = int((seconds % 3600) // 60)
            secs = int(seconds % 60)
            
            if hours > 0:
                return f"{hours}h {minutes}m {secs}s"
            elif minutes > 0:
                return f"{minutes}m {secs}s"
            else:
                return f"{secs}s"
        except:
            return "0s"
    
    def _clean_filename(self, filename: str) -> str:
        """
        Limpiar nombre de archivo removiendo caracteres no válidos.
        
        Args:
            filename: Nombre de archivo original
            
        Returns:
            Nombre de archivo limpio
        """
        # Remover extensión si está presente
        name = os.path.splitext(filename)[0]
        
        # Remover caracteres no válidos
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            name = name.replace(char, '_')
        
        # Remover espacios múltiples y reemplazar por guiones bajos
        name = '_'.join(name.split())
        
        # Limitar longitud
        if len(name) > 50:
            name = name[:50]
        
        return name or 'transcripcion'
