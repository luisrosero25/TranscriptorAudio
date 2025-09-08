"""
Módulo para interfaz con OpenAI Whisper API.

Este módulo se encarga de:
- Configurar cliente de OpenAI
- Enviar audio a Whisper API
- Manejar respuestas y errores
- Implementar reintentos y límites de rate
"""

import os
import time
import logging
from typing import List, Dict, Optional, Any
from pathlib import Path
import openai
from openai import OpenAI
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# Cargar variables de entorno
load_dotenv()


class TranscriptionService:
    """Servicio para transcripción de audio usando OpenAI Whisper."""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Inicializar el servicio de transcripción.
        
        Args:
            api_key: API key de OpenAI (opcional, se lee del .env si no se proporciona)
        """
        self.api_key = api_key or os.getenv("OPENAI_SECRET_KEY")
        
        if not self.api_key:
            raise ValueError("API key de OpenAI no encontrada. Configura OPENAI_SECRET_KEY en .env")
        
        # Inicializar cliente de OpenAI
        try:
            self.client = OpenAI(api_key=self.api_key)
            logger.info("Cliente de OpenAI inicializado correctamente")
        except Exception as e:
            logger.error(f"Error inicializando cliente OpenAI: {str(e)}")
            raise
        
        # Configuraciones por defecto
        self.model = "whisper-1"
        self.response_format = "verbose_json"  # Para obtener timestamps
        self.temperature = 0.0  # Para transcripciones más consistentes
        self.max_retries = 3
        self.retry_delay = 2  # segundos
    
    def transcribe_audio_file(self, 
                            audio_file_path: str, 
                            language: Optional[str] = None,
                            prompt: Optional[str] = None) -> Dict[str, Any]:
        """
        Transcribir un archivo de audio individual.
        
        Args:
            audio_file_path: Ruta al archivo de audio
            language: Código de idioma (ej: 'es', 'en'). None para auto-detección
            prompt: Contexto opcional para mejorar la transcripción
            
        Returns:
            Diccionario con el resultado de la transcripción
        """
        try:
            # Verificar que el archivo existe
            if not os.path.exists(audio_file_path):
                raise FileNotFoundError(f"Archivo no encontrado: {audio_file_path}")
            
            # Verificar tamaño del archivo (límite de 25MB para Whisper)
            file_size_mb = os.path.getsize(audio_file_path) / (1024 * 1024)
            if file_size_mb > 25:
                raise ValueError(f"Archivo demasiado grande: {file_size_mb:.1f}MB (máximo 25MB)")
            
            logger.info(f"Iniciando transcripción de: {audio_file_path}")
            logger.info(f"Tamaño del archivo: {file_size_mb:.1f}MB")
            
            # Preparar parámetros para la API
            transcription_params = {
                "model": self.model,
                "response_format": self.response_format,
                "temperature": self.temperature
            }
            
            if language:
                transcription_params["language"] = language
                logger.info(f"Idioma especificado: {language}")
            
            if prompt:
                transcription_params["prompt"] = prompt
                logger.info("Prompt personalizado incluido")
            
            # Realizar transcripción con reintentos
            result = self._transcribe_with_retries(audio_file_path, transcription_params)
            
            # Procesar y estructurar el resultado
            processed_result = self._process_transcription_result(result, audio_file_path)
            
            logger.info(f"Transcripción completada exitosamente para: {audio_file_path}")
            return processed_result
            
        except Exception as e:
            logger.error(f"Error transcribiendo archivo {audio_file_path}: {str(e)}")
            raise
    
    def transcribe_multiple_files(self, 
                                audio_files: List[str], 
                                language: Optional[str] = None,
                                prompt: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Transcribir múltiples archivos de audio (segmentos).
        
        Args:
            audio_files: Lista de rutas a archivos de audio
            language: Código de idioma para todos los archivos
            prompt: Contexto opcional para mejorar la transcripción
            
        Returns:
            Lista de resultados de transcripción
        """
        results = []
        total_files = len(audio_files)
        
        logger.info(f"Iniciando transcripción de {total_files} archivos")
        
        for i, audio_file in enumerate(audio_files, 1):
            try:
                logger.info(f"Procesando archivo {i}/{total_files}: {os.path.basename(audio_file)}")
                
                result = self.transcribe_audio_file(
                    audio_file_path=audio_file,
                    language=language,
                    prompt=prompt
                )
                
                # Añadir información de segmento
                result['segment_index'] = i - 1
                result['segment_file'] = audio_file
                
                results.append(result)
                
                # Pequeña pausa para respetar rate limits
                if i < total_files:
                    time.sleep(0.5)
                
            except Exception as e:
                logger.error(f"Error procesando archivo {audio_file}: {str(e)}")
                # Continuar con el siguiente archivo en caso de error
                error_result = {
                    'error': str(e),
                    'segment_index': i - 1,
                    'segment_file': audio_file,
                    'text': '',
                    'segments': [],
                    'language': language or 'unknown'
                }
                results.append(error_result)
        
        logger.info(f"Transcripción completada para {len(results)} archivos")
        return results
    
    def _transcribe_with_retries(self, audio_file_path: str, params: Dict[str, Any]) -> Any:
        """
        Realizar transcripción con reintentos automáticos.
        
        Args:
            audio_file_path: Ruta al archivo de audio
            params: Parámetros para la API
            
        Returns:
            Resultado de la transcripción
        """
        last_exception = None
        
        for attempt in range(self.max_retries):
            try:
                with open(audio_file_path, "rb") as audio_file:
                    result = self.client.audio.transcriptions.create(
                        file=audio_file,
                        **params
                    )
                return result
                
            except Exception as e:
                last_exception = e
                logger.warning(f"Intento {attempt + 1} fallido: {str(e)}")
                
                if attempt < self.max_retries - 1:
                    wait_time = self.retry_delay * (2 ** attempt)  # Backoff exponencial
                    logger.info(f"Reintentando en {wait_time} segundos...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Todos los intentos fallaron para {audio_file_path}")
        
        raise last_exception
    
    def _process_transcription_result(self, result: Any, audio_file_path: str) -> Dict[str, Any]:
        """
        Procesar y estructurar el resultado de la transcripción.
        
        Args:
            result: Resultado crudo de la API
            audio_file_path: Ruta del archivo transcrito
            
        Returns:
            Resultado estructurado
        """
        try:
            # Convertir el resultado a diccionario si es necesario
            if hasattr(result, 'model_dump'):
                result_dict = result.model_dump()
            elif hasattr(result, 'to_dict'):
                result_dict = result.to_dict()
            else:
                result_dict = dict(result)
            
            # Estructurar resultado
            processed_result = {
                'file_path': audio_file_path,
                'text': result_dict.get('text', ''),
                'language': result_dict.get('language', 'unknown'),
                'duration': result_dict.get('duration', 0),
                'segments': result_dict.get('segments', []),
                'words': result_dict.get('words', []),
                'timestamp': time.time()
            }
            
            # Calcular estadísticas adicionales
            if processed_result['segments']:
                processed_result['total_segments'] = len(processed_result['segments'])
                processed_result['confidence_scores'] = [
                    seg.get('no_speech_prob', 0) for seg in processed_result['segments']
                ]
                processed_result['avg_confidence'] = (
                    sum(processed_result['confidence_scores']) / 
                    len(processed_result['confidence_scores'])
                ) if processed_result['confidence_scores'] else 0
            
            return processed_result
            
        except Exception as e:
            logger.error(f"Error procesando resultado de transcripción: {str(e)}")
            # Retornar estructura mínima en caso de error
            return {
                'file_path': audio_file_path,
                'text': getattr(result, 'text', str(result)),
                'language': 'unknown',
                'duration': 0,
                'segments': [],
                'words': [],
                'timestamp': time.time(),
                'error': str(e)
            }
    
    def combine_transcriptions(self, transcription_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Combinar múltiples transcripciones en una sola.
        
        Args:
            transcription_results: Lista de resultados de transcripción
            
        Returns:
            Transcripción combinada
        """
        if not transcription_results:
            return {
                'text': '',
                'language': 'unknown',
                'total_duration': 0,
                'segments': [],
                'total_segments': 0
            }
        
        # Filtrar resultados con errores
        valid_results = [r for r in transcription_results if not r.get('error')]
        
        if not valid_results:
            logger.error("No hay transcripciones válidas para combinar")
            return {
                'text': '',
                'language': 'unknown',
                'total_duration': 0,
                'segments': [],
                'total_segments': 0,
                'errors': [r.get('error') for r in transcription_results if r.get('error')]
            }
        
        # Combinar texto
        combined_text = ' '.join(result['text'].strip() for result in valid_results if result['text'].strip())
        
        # Detectar idioma más común
        languages = [r['language'] for r in valid_results if r.get('language')]
        most_common_language = max(set(languages), key=languages.count) if languages else 'unknown'
        
        # Combinar segmentos con ajuste de timestamps
        combined_segments = []
        time_offset = 0
        
        for result in valid_results:
            for segment in result.get('segments', []):
                adjusted_segment = segment.copy()
                adjusted_segment['start'] += time_offset
                adjusted_segment['end'] += time_offset
                combined_segments.append(adjusted_segment)
            
            # Actualizar offset para el siguiente segmento
            if result.get('duration'):
                time_offset += result['duration']
        
        # Calcular duración total
        total_duration = sum(r.get('duration', 0) for r in valid_results)
        
        combined_result = {
            'text': combined_text,
            'language': most_common_language,
            'total_duration': total_duration,
            'segments': combined_segments,
            'total_segments': len(combined_segments),
            'source_files': [r['file_path'] for r in valid_results],
            'timestamp': time.time(),
            'errors': [r.get('error') for r in transcription_results if r.get('error')]
        }
        
        logger.info(f"Transcripciones combinadas: {len(valid_results)} archivos, {total_duration:.1f}s total")
        return combined_result
    
    def estimate_cost(self, audio_duration_minutes: float) -> Dict[str, float]:
        """
        Estimar el costo de transcripción basado en la duración.
        
        Args:
            audio_duration_minutes: Duración del audio en minutos
            
        Returns:
            Diccionario con estimación de costos
        """
        # Precios de OpenAI Whisper (actualizados a 2024)
        price_per_minute = 0.006  # USD por minuto
        
        estimated_cost = audio_duration_minutes * price_per_minute
        
        return {
            'duration_minutes': audio_duration_minutes,
            'estimated_cost_usd': round(estimated_cost, 4),
            'price_per_minute': price_per_minute,
            'currency': 'USD'
        }
