"""
Módulo para detección y diferenciación de hablantes.

Este módulo se encarga de:
- Analizar patrones de voz
- Agrupar segmentos por hablante
- Asignar etiquetas a hablantes
- Manejar cambios de hablante
"""

import logging
import numpy as np
from typing import List, Dict, Any, Tuple, Optional
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
import json

logger = logging.getLogger(__name__)


class SpeakerDetection:
    """Clase para detectar y diferenciar hablantes en transcripciones."""
    
    def __init__(self, max_speakers: int = 5, min_speakers: int = 1):
        """
        Inicializar el detector de hablantes.
        
        Args:
            max_speakers: Número máximo de hablantes esperados
            min_speakers: Número mínimo de hablantes
        """
        self.max_speakers = max_speakers
        self.min_speakers = min_speakers
        self.scaler = StandardScaler()
        logger.info(f"SpeakerDetection inicializado (min: {min_speakers}, max: {max_speakers})")
    
    def detect_speakers(self, transcription_result: Dict[str, Any], 
                       expected_speakers: Optional[int] = None) -> Dict[str, Any]:
        """
        Detectar hablantes en el resultado de transcripción.
        
        Args:
            transcription_result: Resultado de transcripción de Whisper
            expected_speakers: Número esperado de hablantes (opcional)
            
        Returns:
            Resultado con hablantes detectados y etiquetados
        """
        try:
            segments = transcription_result.get('segments', [])
            
            if not segments:
                logger.warning("No hay segmentos para analizar")
                return self._create_single_speaker_result(transcription_result)
            
            logger.info(f"Analizando {len(segments)} segmentos para detectar hablantes")
            
            # Extraer características de los segmentos
            features = self._extract_segment_features(segments)
            
            if len(features) < 2:
                logger.info("Muy pocos segmentos para clustering, asumiendo un solo hablante")
                return self._create_single_speaker_result(transcription_result)
            
            # Determinar número óptimo de hablantes
            optimal_speakers = self._determine_optimal_speakers(
                features, expected_speakers
            )
            
            # Realizar clustering para agrupar segmentos por hablante
            speaker_labels = self._cluster_speakers(features, optimal_speakers)
            
            # Asignar etiquetas de hablantes a los segmentos
            labeled_segments = self._assign_speaker_labels(segments, speaker_labels)
            
            # Refinar asignaciones basándose en continuidad temporal
            refined_segments = self._refine_speaker_assignments(labeled_segments)
            
            # Generar estadísticas de hablantes
            speaker_stats = self._generate_speaker_statistics(refined_segments)
            
            # Crear resultado final
            result = self._create_speaker_detection_result(
                transcription_result, refined_segments, speaker_stats, optimal_speakers
            )
            
            logger.info(f"Detección completada: {optimal_speakers} hablantes identificados")
            return result
            
        except Exception as e:
            logger.error(f"Error en detección de hablantes: {str(e)}")
            # Retornar resultado con un solo hablante en caso de error
            return self._create_single_speaker_result(transcription_result, error=str(e))
    
    def _extract_segment_features(self, segments: List[Dict[str, Any]]) -> np.ndarray:
        """
        Extraer características de los segmentos para clustering.
        
        Args:
            segments: Lista de segmentos de transcripción
            
        Returns:
            Array de características
        """
        features = []
        
        for segment in segments:
            # Características básicas disponibles en Whisper
            segment_features = []
            
            # Duración del segmento
            duration = segment.get('end', 0) - segment.get('start', 0)
            segment_features.append(duration)
            
            # Probabilidad de no-voz (útil para identificar patrones de voz)
            no_speech_prob = segment.get('no_speech_prob', 0.5)
            segment_features.append(no_speech_prob)
            
            # Temperatura media (si está disponible)
            temperature = segment.get('temperature', 0.0)
            segment_features.append(temperature)
            
            # Longitud del texto (proxy para velocidad de habla)
            text_length = len(segment.get('text', '').strip())
            segment_features.append(text_length)
            
            # Densidad de palabras (palabras por segundo)
            words_per_second = text_length / duration if duration > 0 else 0
            segment_features.append(words_per_second)
            
            # Características del texto
            text = segment.get('text', '').strip().lower()
            
            # Número de pausas (aproximado por comas y puntos)
            pause_indicators = text.count(',') + text.count('.') + text.count('...')
            segment_features.append(pause_indicators)
            
            # Características de puntuación
            question_marks = text.count('?')
            exclamations = text.count('!')
            segment_features.append(question_marks + exclamations)
            
            # Longitud promedio de palabras
            words = text.split()
            avg_word_length = sum(len(word) for word in words) / len(words) if words else 0
            segment_features.append(avg_word_length)
            
            features.append(segment_features)
        
        features_array = np.array(features)
        
        # Normalizar características
        if len(features_array) > 1:
            features_array = self.scaler.fit_transform(features_array)
        
        logger.info(f"Extraídas {features_array.shape[1]} características de {len(segments)} segmentos")
        return features_array
    
    def _determine_optimal_speakers(self, features: np.ndarray, 
                                  expected_speakers: Optional[int] = None) -> int:
        """
        Determinar el número óptimo de hablantes usando métodos de clustering.
        
        Args:
            features: Características de los segmentos
            expected_speakers: Número esperado de hablantes
            
        Returns:
            Número óptimo de hablantes
        """
        if expected_speakers and self.min_speakers <= expected_speakers <= self.max_speakers:
            logger.info(f"Usando número esperado de hablantes: {expected_speakers}")
            return expected_speakers
        
        if len(features) < 2:
            return 1
        
        # Evaluar diferentes números de clusters
        max_clusters = min(len(features), self.max_speakers)
        min_clusters = max(self.min_speakers, 2)
        
        best_score = -1
        best_k = min_clusters
        
        for k in range(min_clusters, max_clusters + 1):
            try:
                kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
                labels = kmeans.fit_predict(features)
                
                # Calcular score de silhouette
                score = silhouette_score(features, labels)
                
                logger.debug(f"K={k}, Silhouette Score={score:.3f}")
                
                if score > best_score:
                    best_score = score
                    best_k = k
                    
            except Exception as e:
                logger.warning(f"Error evaluando k={k}: {str(e)}")
                continue
        
        logger.info(f"Número óptimo de hablantes determinado: {best_k} (score: {best_score:.3f})")
        return best_k
    
    def _cluster_speakers(self, features: np.ndarray, n_speakers: int) -> np.ndarray:
        """
        Realizar clustering para agrupar segmentos por hablante.
        
        Args:
            features: Características de los segmentos
            n_speakers: Número de hablantes
            
        Returns:
            Etiquetas de cluster para cada segmento
        """
        try:
            kmeans = KMeans(n_clusters=n_speakers, random_state=42, n_init=10)
            labels = kmeans.fit_predict(features)
            
            logger.info(f"Clustering completado con {n_speakers} grupos")
            return labels
            
        except Exception as e:
            logger.error(f"Error en clustering: {str(e)}")
            # Retornar etiquetas por defecto (todos los segmentos al mismo hablante)
            return np.zeros(len(features), dtype=int)
    
    def _assign_speaker_labels(self, segments: List[Dict[str, Any]], 
                              speaker_labels: np.ndarray) -> List[Dict[str, Any]]:
        """
        Asignar etiquetas de hablantes a los segmentos.
        
        Args:
            segments: Segmentos originales
            speaker_labels: Etiquetas de hablante para cada segmento
            
        Returns:
            Segmentos con etiquetas de hablante asignadas
        """
        labeled_segments = []
        
        for i, segment in enumerate(segments):
            labeled_segment = segment.copy()
            speaker_id = int(speaker_labels[i]) if i < len(speaker_labels) else 0
            labeled_segment['speaker_id'] = speaker_id
            labeled_segment['speaker_label'] = f"HABLANTE_{speaker_id + 1}"
            labeled_segments.append(labeled_segment)
        
        return labeled_segments
    
    def _refine_speaker_assignments(self, segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Refinar asignaciones de hablantes basándose en continuidad temporal.
        
        Args:
            segments: Segmentos con asignaciones iniciales
            
        Returns:
            Segmentos con asignaciones refinadas
        """
        if len(segments) < 3:
            return segments
        
        refined_segments = segments.copy()
        
        # Suavizar cambios muy frecuentes de hablante
        for i in range(1, len(refined_segments) - 1):
            prev_speaker = refined_segments[i - 1]['speaker_id']
            curr_speaker = refined_segments[i]['speaker_id']
            next_speaker = refined_segments[i + 1]['speaker_id']
            
            # Si el segmento actual es diferente pero los vecinos son iguales,
            # y el segmento actual es muy corto, asignarlo a los vecinos
            current_duration = (
                refined_segments[i].get('end', 0) - 
                refined_segments[i].get('start', 0)
            )
            
            if (prev_speaker == next_speaker and 
                curr_speaker != prev_speaker and 
                current_duration < 2.0):  # Menos de 2 segundos
                
                refined_segments[i]['speaker_id'] = prev_speaker
                refined_segments[i]['speaker_label'] = f"HABLANTE_{prev_speaker + 1}"
                logger.debug(f"Segmento {i} reasignado de {curr_speaker} a {prev_speaker}")
        
        return refined_segments
    
    def _generate_speaker_statistics(self, segments: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        """
        Generar estadísticas para cada hablante detectado.
        
        Args:
            segments: Segmentos con hablantes asignados
            
        Returns:
            Estadísticas por hablante
        """
        speaker_stats = {}
        
        for segment in segments:
            speaker_id = segment['speaker_id']
            speaker_label = segment['speaker_label']
            
            if speaker_label not in speaker_stats:
                speaker_stats[speaker_label] = {
                    'speaker_id': speaker_id,
                    'total_duration': 0,
                    'segment_count': 0,
                    'total_words': 0,
                    'segments': []
                }
            
            duration = segment.get('end', 0) - segment.get('start', 0)
            words = len(segment.get('text', '').split())
            
            speaker_stats[speaker_label]['total_duration'] += duration
            speaker_stats[speaker_label]['segment_count'] += 1
            speaker_stats[speaker_label]['total_words'] += words
            speaker_stats[speaker_label]['segments'].append({
                'start': segment.get('start', 0),
                'end': segment.get('end', 0),
                'duration': duration,
                'text': segment.get('text', '').strip()
            })
        
        # Calcular porcentajes y estadísticas adicionales
        total_duration = sum(stats['total_duration'] for stats in speaker_stats.values())
        
        for speaker_label, stats in speaker_stats.items():
            stats['duration_percentage'] = (
                (stats['total_duration'] / total_duration * 100) if total_duration > 0 else 0
            )
            stats['avg_segment_duration'] = (
                stats['total_duration'] / stats['segment_count'] if stats['segment_count'] > 0 else 0
            )
            stats['words_per_minute'] = (
                (stats['total_words'] / (stats['total_duration'] / 60)) 
                if stats['total_duration'] > 0 else 0
            )
        
        return speaker_stats
    
    def _create_speaker_detection_result(self, original_result: Dict[str, Any],
                                       labeled_segments: List[Dict[str, Any]],
                                       speaker_stats: Dict[str, Dict[str, Any]],
                                       n_speakers: int) -> Dict[str, Any]:
        """
        Crear el resultado final con información de hablantes.
        
        Args:
            original_result: Resultado original de transcripción
            labeled_segments: Segmentos con hablantes asignados
            speaker_stats: Estadísticas de hablantes
            n_speakers: Número de hablantes detectados
            
        Returns:
            Resultado completo con detección de hablantes
        """
        result = original_result.copy()
        
        # Actualizar segmentos con información de hablantes
        result['segments'] = labeled_segments
        
        # Añadir información de hablantes
        result['speaker_detection'] = {
            'speakers_detected': n_speakers,
            'speaker_stats': speaker_stats,
            'method': 'clustering_based',
            'features_used': [
                'segment_duration', 'no_speech_prob', 'temperature',
                'text_length', 'words_per_second', 'pause_indicators',
                'punctuation_density', 'avg_word_length'
            ]
        }
        
        # Generar texto organizado por hablante
        result['text_by_speaker'] = self._generate_text_by_speaker(labeled_segments)
        
        # Generar conversación estructurada
        result['conversation'] = self._generate_conversation_structure(labeled_segments)
        
        return result
    
    def _generate_text_by_speaker(self, segments: List[Dict[str, Any]]) -> Dict[str, str]:
        """
        Generar texto agrupado por hablante.
        
        Args:
            segments: Segmentos con hablantes asignados
            
        Returns:
            Texto agrupado por hablante
        """
        text_by_speaker = {}
        
        for segment in segments:
            speaker_label = segment['speaker_label']
            text = segment.get('text', '').strip()
            
            if speaker_label not in text_by_speaker:
                text_by_speaker[speaker_label] = []
            
            if text:
                text_by_speaker[speaker_label].append(text)
        
        # Unir textos de cada hablante
        for speaker in text_by_speaker:
            text_by_speaker[speaker] = ' '.join(text_by_speaker[speaker])
        
        return text_by_speaker
    
    def _generate_conversation_structure(self, segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Generar estructura de conversación con turnos de habla.
        
        Args:
            segments: Segmentos con hablantes asignados
            
        Returns:
            Lista de turnos de conversación
        """
        conversation = []
        current_speaker = None
        current_turn = None
        
        for segment in segments:
            speaker_label = segment['speaker_label']
            text = segment.get('text', '').strip()
            start_time = segment.get('start', 0)
            end_time = segment.get('end', 0)
            
            if not text:
                continue
            
            # Si es el mismo hablante, continuar el turno actual
            if speaker_label == current_speaker and current_turn:
                current_turn['text'] += f" {text}"
                current_turn['end_time'] = end_time
                current_turn['segments'].append({
                    'start': start_time,
                    'end': end_time,
                    'text': text
                })
            else:
                # Nuevo turno de habla
                if current_turn:
                    conversation.append(current_turn)
                
                current_turn = {
                    'speaker': speaker_label,
                    'start_time': start_time,
                    'end_time': end_time,
                    'text': text,
                    'segments': [{
                        'start': start_time,
                        'end': end_time,
                        'text': text
                    }]
                }
                current_speaker = speaker_label
        
        # Añadir el último turno
        if current_turn:
            conversation.append(current_turn)
        
        return conversation
    
    def _create_single_speaker_result(self, transcription_result: Dict[str, Any], 
                                    error: Optional[str] = None) -> Dict[str, Any]:
        """
        Crear resultado para un solo hablante (fallback).
        
        Args:
            transcription_result: Resultado original de transcripción
            error: Mensaje de error opcional
            
        Returns:
            Resultado con un solo hablante
        """
        result = transcription_result.copy()
        
        # Asignar todos los segmentos al mismo hablante
        segments = result.get('segments', [])
        for segment in segments:
            segment['speaker_id'] = 0
            segment['speaker_label'] = "HABLANTE_1"
        
        # Estadísticas básicas
        total_duration = sum(
            seg.get('end', 0) - seg.get('start', 0) for seg in segments
        )
        total_words = sum(len(seg.get('text', '').split()) for seg in segments)
        
        speaker_stats = {
            'HABLANTE_1': {
                'speaker_id': 0,
                'total_duration': total_duration,
                'segment_count': len(segments),
                'total_words': total_words,
                'duration_percentage': 100.0,
                'avg_segment_duration': total_duration / len(segments) if segments else 0,
                'words_per_minute': (total_words / (total_duration / 60)) if total_duration > 0 else 0
            }
        }
        
        result['speaker_detection'] = {
            'speakers_detected': 1,
            'speaker_stats': speaker_stats,
            'method': 'single_speaker_fallback',
            'note': error or 'Insufficient data for multi-speaker detection'
        }
        
        result['text_by_speaker'] = {
            'HABLANTE_1': result.get('text', '')
        }
        
        result['conversation'] = [{
            'speaker': 'HABLANTE_1',
            'start_time': 0,
            'end_time': total_duration,
            'text': result.get('text', ''),
            'segments': segments
        }] if result.get('text') else []
        
        return result
