#!/usr/bin/env python3
"""
TranscriptorAudio - Aplicación para transcripción de audio con detección de hablantes

Este script principal permite transcribir archivos MP3 a texto utilizando OpenAI Whisper,
con capacidad de detectar y diferenciar múltiples hablantes.

Uso:
    python main.py --input archivo.mp3 [opciones]

Ejemplo:
    python main.py --input reunion.mp3 --speakers 3 --format txt json --verbose
"""

import os
import sys
import argparse
import logging
from pathlib import Path
from typing import Optional, List
from dotenv import load_dotenv

# Importar módulos locales
from src.simple_audio_processor import AudioProcessor
from src.transcription_service import TranscriptionService
from src.speaker_detection import SpeakerDetection
from src.output_formatter import OutputFormatter

# Configurar logging
def setup_logging(verbose: bool = False):
    """Configurar sistema de logging."""
    level = logging.DEBUG if verbose else logging.INFO
    format_str = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    logging.basicConfig(
        level=level,
        format=format_str,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('transcriptor_audio.log')
        ]
    )
    
    # Reducir verbosidad de librerías externas
    logging.getLogger('openai').setLevel(logging.WARNING)
    logging.getLogger('httpx').setLevel(logging.WARNING)
    logging.getLogger('pydub').setLevel(logging.WARNING)


class TranscriptorAudio:
    """Clase principal para la aplicación de transcripción de audio."""
    
    def __init__(self, verbose: bool = False):
        """
        Inicializar la aplicación.
        
        Args:
            verbose: Activar logging detallado
        """
        setup_logging(verbose)
        self.logger = logging.getLogger(__name__)
        
        # Cargar variables de entorno
        load_dotenv()
        
        # Inicializar componentes
        self.audio_processor = None
        self.transcription_service = None
        self.speaker_detection = None
        self.output_formatter = None
        
        self.logger.info("TranscriptorAudio inicializado")
    
    def initialize_components(self, output_dir: str = "./output", max_speakers: int = 5):
        """
        Inicializar todos los componentes de la aplicación.
        
        Args:
            output_dir: Directorio de salida
            max_speakers: Número máximo de hablantes
        """
        try:
            self.logger.info("Inicializando componentes...")
            
            # Audio Processor
            self.audio_processor = AudioProcessor()
            self.logger.info("✓ AudioProcessor inicializado")
            
            # Transcription Service
            self.transcription_service = TranscriptionService()
            self.logger.info("✓ TranscriptionService inicializado")
            
            # Speaker Detection
            self.speaker_detection = SpeakerDetection(max_speakers=max_speakers)
            self.logger.info("✓ SpeakerDetection inicializado")
            
            # Output Formatter
            self.output_formatter = OutputFormatter(output_dir=output_dir)
            self.logger.info("✓ OutputFormatter inicializado")
            
            self.logger.info("Todos los componentes inicializados correctamente")
            
        except Exception as e:
            self.logger.error(f"Error inicializando componentes: {str(e)}")
            raise
    
    def process_audio_file(self, 
                          input_file: str,
                          output_dir: str = "./output",
                          output_formats: List[str] = None,
                          expected_speakers: Optional[int] = None,
                          language: Optional[str] = None,
                          max_speakers: int = 5) -> dict:
        """
        Procesar archivo de audio completo.
        
        Args:
            input_file: Ruta al archivo de audio MP3
            output_dir: Directorio de salida
            output_formats: Formatos de salida ['txt', 'json', 'csv']
            expected_speakers: Número esperado de hablantes
            language: Código de idioma (ej: 'es', 'en')
            max_speakers: Número máximo de hablantes
            
        Returns:
            Diccionario con resultados del procesamiento
        """
        try:
            self.logger.info(f"Iniciando procesamiento de: {input_file}")
            
            # Verificar que el archivo existe
            if not os.path.exists(input_file):
                raise FileNotFoundError(f"Archivo no encontrado: {input_file}")
            
            # Inicializar componentes
            self.initialize_components(output_dir, max_speakers)
            
            # Paso 1: Procesar audio
            self.logger.info("Paso 1/4: Procesando archivo de audio...")
            audio_info = self.audio_processor.get_audio_info(input_file)
            self.logger.info(f"Información del audio: {audio_info['duration_formatted']}, "
                           f"{audio_info['file_size_mb']:.1f}MB")
            
            # Mostrar estimación de costo
            cost_estimate = self.transcription_service.estimate_cost(
                audio_info['duration_seconds'] / 60
            )
            self.logger.info(f"Costo estimado: ${cost_estimate['estimated_cost_usd']:.4f} USD")
            
            # Preparar audio para transcripción
            prepared_files = self.audio_processor.prepare_audio_for_transcription(input_file)
            self.logger.info(f"Audio preparado en {len(prepared_files)} segmento(s)")
            
            # Paso 2: Transcribir audio
            self.logger.info("Paso 2/4: Transcribiendo audio...")
            if len(prepared_files) == 1:
                # Archivo único
                transcription_result = self.transcription_service.transcribe_audio_file(
                    prepared_files[0], language=language
                )
            else:
                # Múltiples segmentos
                transcription_results = self.transcription_service.transcribe_multiple_files(
                    prepared_files, language=language
                )
                transcription_result = self.transcription_service.combine_transcriptions(
                    transcription_results
                )
            
            self.logger.info(f"Transcripción completada. Idioma detectado: {transcription_result.get('language', 'N/A')}")
            
            # Paso 3: Detectar hablantes
            self.logger.info("Paso 3/4: Detectando hablantes...")
            final_result = self.speaker_detection.detect_speakers(
                transcription_result, expected_speakers
            )
            
            speakers_detected = final_result.get('speaker_detection', {}).get('speakers_detected', 1)
            self.logger.info(f"Hablantes detectados: {speakers_detected}")
            
            # Paso 4: Exportar resultados
            self.logger.info("Paso 4/4: Exportando resultados...")
            output_name = os.path.splitext(os.path.basename(input_file))[0]
            
            if output_formats is None:
                output_formats = ['txt', 'json']
            
            exported_files = self.output_formatter.export_transcription(
                final_result, output_name, output_formats
            )
            
            # Limpiar archivos temporales
            self.audio_processor.cleanup()
            
            # Preparar resumen de resultados
            result_summary = {
                'input_file': input_file,
                'audio_info': audio_info,
                'transcription': {
                    'language': final_result.get('language', 'unknown'),
                    'total_duration': final_result.get('total_duration', 0),
                    'speakers_detected': speakers_detected,
                    'total_words': len(final_result.get('text', '').split()),
                    'total_segments': len(final_result.get('segments', []))
                },
                'exported_files': exported_files,
                'cost_estimate': cost_estimate
            }
            
            self.logger.info("✅ Procesamiento completado exitosamente")
            return result_summary
            
        except Exception as e:
            self.logger.error(f"❌ Error en el procesamiento: {str(e)}")
            # Limpiar recursos en caso de error
            if self.audio_processor:
                self.audio_processor.cleanup()
            raise
    
    def print_results_summary(self, results: dict):
        """
        Imprimir resumen de resultados en consola.
        
        Args:
            results: Resultados del procesamiento
        """
        print("\n" + "="*60)
        print("🎯 RESUMEN DE TRANSCRIPCIÓN")
        print("="*60)
        
        # Información del archivo
        print(f"📁 Archivo: {os.path.basename(results['input_file'])}")
        print(f"⏱️  Duración: {results['audio_info']['duration_formatted']}")
        print(f"💾 Tamaño: {results['audio_info']['file_size_mb']:.1f} MB")
        
        # Resultados de transcripción
        transcription = results['transcription']
        print(f"🗣️  Hablantes detectados: {transcription['speakers_detected']}")
        print(f"🌍 Idioma: {transcription['language']}")
        print(f"📝 Total de palabras: {transcription['total_words']:,}")
        print(f"📊 Segmentos procesados: {transcription['total_segments']}")
        
        # Costo
        cost = results['cost_estimate']
        print(f"💰 Costo estimado: ${cost['estimated_cost_usd']:.4f} USD")
        
        # Archivos generados
        print("\n📂 Archivos generados:")
        for format_type, file_path in results['exported_files'].items():
            print(f"   • {format_type.upper()}: {os.path.basename(file_path)}")
        
        print("\n✅ Transcripción completada exitosamente!")
        print("="*60)


def create_argument_parser():
    """Crear parser de argumentos de línea de comandos."""
    parser = argparse.ArgumentParser(
        description="TranscriptorAudio - Transcripción de audio con detección de hablantes",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:
  python main.py --input reunion.mp3
  python main.py --input conferencia.mp3 --speakers 4 --format txt json csv
  python main.py --input entrevista.mp3 --language es --output ./resultados
  python main.py --input podcast.mp3 --max-speakers 3 --verbose
        """
    )
    
    # Argumentos obligatorios
    parser.add_argument(
        '--input', '-i',
        required=True,
        help='Archivo MP3 de entrada para transcribir'
    )
    
    # Argumentos opcionales
    parser.add_argument(
        '--output', '-o',
        default='./output',
        help='Directorio de salida (default: ./output)'
    )
    
    parser.add_argument(
        '--format', '-f',
        nargs='+',
        choices=['txt', 'json', 'csv', 'summary'],
        default=['txt', 'json'],
        help='Formatos de salida (default: txt json)'
    )
    
    parser.add_argument(
        '--speakers', '-s',
        type=int,
        help='Número esperado de hablantes (opcional)'
    )
    
    parser.add_argument(
        '--max-speakers',
        type=int,
        default=5,
        help='Número máximo de hablantes a detectar (default: 5)'
    )
    
    parser.add_argument(
        '--language', '-l',
        help='Código de idioma (ej: es, en, fr) - auto-detección si no se especifica'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Activar logging detallado'
    )
    
    return parser


def main():
    """Función principal de la aplicación."""
    parser = create_argument_parser()
    args = parser.parse_args()
    
    try:
        # Crear instancia de la aplicación
        app = TranscriptorAudio(verbose=args.verbose)
        
        # Procesar archivo de audio
        results = app.process_audio_file(
            input_file=args.input,
            output_dir=args.output,
            output_formats=args.format,
            expected_speakers=args.speakers,
            language=args.language,
            max_speakers=args.max_speakers
        )
        
        # Mostrar resumen de resultados
        app.print_results_summary(results)
        
        return 0
        
    except KeyboardInterrupt:
        print("\n⏹️  Proceso interrumpido por el usuario")
        return 1
        
    except FileNotFoundError as e:
        print(f"❌ Error: {str(e)}")
        return 1
        
    except ValueError as e:
        print(f"❌ Error de configuración: {str(e)}")
        return 1
        
    except Exception as e:
        print(f"❌ Error inesperado: {str(e)}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
