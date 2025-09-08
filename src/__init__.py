"""
TranscriptorAudio - Aplicación para transcripción de audio con detección de hablantes

Este paquete proporciona herramientas para transcribir archivos MP3 a texto
utilizando OpenAI Whisper API, con capacidad de detectar y diferenciar hablantes.

Módulos:
- audio_processor: Procesamiento y preparación de archivos de audio
- transcription_service: Interfaz con OpenAI Whisper API
- speaker_detection: Detección y diferenciación de hablantes
- output_formatter: Formateo y exportación de resultados
"""

__version__ = "1.0.0"
__author__ = "TranscriptorAudio Team"

from .simple_audio_processor import AudioProcessor
from .transcription_service import TranscriptionService
from .speaker_detection import SpeakerDetection
from .output_formatter import OutputFormatter

__all__ = [
    "AudioProcessor",
    "TranscriptionService", 
    "SpeakerDetection",
    "OutputFormatter"
]
