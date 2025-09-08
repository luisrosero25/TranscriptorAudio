# Plan de Desarrollo - Aplicación de Transcripción de Audio con Detección de Hablantes

## 📋 Descripción del Proyecto

Desarrollar una aplicación en Python que permita transcribir archivos de audio MP3 a texto, con la capacidad de detectar y diferenciar entre múltiples hablantes utilizando la API de OpenAI Whisper.

## 🎯 Objetivos

### Objetivos Principales:
1. **Transcripción de Audio**: Convertir archivos MP3 a texto utilizando OpenAI Whisper
2. **Detección de Hablantes**: Identificar y separar diferentes voces en la conversación
3. **Formato Estructurado**: Presentar la transcripción organizada por hablante
4. **Interfaz Simple**: Crear una aplicación fácil de usar desde línea de comandos

### Objetivos Secundarios:
- Manejo de archivos de diferentes duraciones
- Exportación de resultados en múltiples formatos (TXT, JSON, CSV)
- Timestamps para cada intervención
- Configuración flexible de parámetros

## 🛠️ Tecnologías y Herramientas

### APIs y Servicios:
- **OpenAI Whisper API**: Para transcripción de audio
- **Python-dotenv**: Para manejo de variables de entorno
- **OpenAI Python SDK**: Cliente oficial de OpenAI

### Librerías de Python:
- **pydub**: Manipulación y procesamiento de archivos de audio
- **ffmpeg-python**: Conversión de formatos de audio
- **requests**: Para llamadas HTTP a APIs
- **json**: Manejo de datos JSON
- **argparse**: Interfaz de línea de comandos
- **datetime**: Manejo de timestamps
- **os**: Operaciones del sistema operativo

### Herramientas de Sistema:
- **FFmpeg**: Requerido por pydub para procesamiento de audio

## 📐 Arquitectura de la Aplicación

### Estructura de Archivos:
```
TranscriptorAudio/
├── .env                          # Variables de entorno (API keys)
├── requirements.txt              # Dependencias de Python
├── main.py                      # Archivo principal de la aplicación
├── src/
│   ├── __init__.py
│   ├── audio_processor.py       # Procesamiento de archivos de audio
│   ├── transcription_service.py # Servicio de transcripción
│   ├── speaker_detection.py     # Detección de hablantes
│   └── output_formatter.py      # Formateo de resultados
├── output/                      # Carpeta para archivos de salida
├── temp/                        # Archivos temporales
├── tests/                       # Pruebas unitarias
└── docs/                        # Documentación adicional
```

### Componentes Principales:

#### 1. AudioProcessor (`audio_processor.py`)
- **Función**: Procesar y preparar archivos de audio
- **Responsabilidades**:
  - Validar formato de archivo MP3
  - Convertir a formato compatible con Whisper
  - Dividir archivos largos en segmentos manejables
  - Optimizar calidad de audio para transcripción

#### 2. TranscriptionService (`transcription_service.py`)
- **Función**: Interfaz con OpenAI Whisper API
- **Responsabilidades**:
  - Configurar cliente de OpenAI
  - Enviar audio a Whisper API
  - Manejar respuestas y errores
  - Implementar reintentos y límites de rate

#### 3. SpeakerDetection (`speaker_detection.py`)
- **Función**: Detectar y diferenciar hablantes
- **Responsabilidades**:
  - Analizar patrones de voz
  - Agrupar segmentos por hablante
  - Asignar etiquetas a hablantes
  - Manejar cambios de hablante

#### 4. OutputFormatter (`output_formatter.py`)
- **Función**: Formatear y exportar resultados
- **Responsabilidades**:
  - Estructurar transcripción por hablante
  - Añadir timestamps
  - Exportar en múltiples formatos
  - Generar resúmenes

## 🔄 Flujo de Trabajo

### Fase 1: Preparación
1. **Configuración del Entorno**
   - Instalar dependencias
   - Configurar variables de entorno
   - Verificar FFmpeg

2. **Validación de Entrada**
   - Verificar archivo MP3 existe
   - Validar formato de audio
   - Comprobar tamaño y duración

### Fase 2: Procesamiento de Audio
1. **Análisis Inicial**
   - Cargar archivo MP3
   - Extraer metadatos
   - Determinar estrategia de segmentación

2. **Preparación para API**
   - Convertir a formato WAV si es necesario
   - Dividir en segmentos de máximo 25MB
   - Optimizar calidad para transcripción

### Fase 3: Transcripción
1. **Llamada a Whisper API**
   - Enviar segmentos a OpenAI
   - Configurar parámetros de transcripción
   - Manejar respuestas asíncronas

2. **Procesamiento de Respuestas**
   - Combinar transcripciones de segmentos
   - Extraer timestamps
   - Identificar confianza de transcripción

### Fase 4: Detección de Hablantes
1. **Análisis de Voz**
   - Utilizar información de Whisper
   - Aplicar algoritmos de clustering
   - Detectar cambios de hablante

2. **Etiquetado**
   - Asignar IDs a hablantes
   - Crear mapeo de tiempo-hablante
   - Validar coherencia

### Fase 5: Formateo y Salida
1. **Estructuración**
   - Organizar por hablante y tiempo
   - Añadir metadatos
   - Calcular estadísticas

2. **Exportación**
   - Generar archivo TXT legible
   - Crear JSON estructurado
   - Opcional: CSV para análisis

## ⚙️ Configuración y Parámetros

### Variables de Entorno:
- `OPENAI_SECRET_KEY`: API key de OpenAI (ya configurada)
- `MAX_SEGMENT_SIZE`: Tamaño máximo de segmento en MB (default: 20)
- `OUTPUT_FORMAT`: Formato de salida por defecto (default: "txt")

### Parámetros de Línea de Comandos:
- `--input`: Archivo MP3 de entrada (obligatorio)
- `--output`: Directorio de salida (default: "./output")
- `--format`: Formato de salida (txt, json, csv)
- `--speakers`: Número máximo de hablantes esperados
- `--language`: Idioma del audio (auto-detección por defecto)
- `--verbose`: Modo detallado de logging

## 📊 Formato de Salida

### Archivo TXT:
```
=== TRANSCRIPCIÓN DE AUDIO ===
Archivo: reunion.mp3
Duración: 15:30
Fecha: 2025-08-23 14:30:00

[HABLANTE 1] (00:00:05): Buen día a todos, vamos a comenzar la reunión...
[HABLANTE 2] (00:00:15): Perfecto, tengo algunas actualizaciones que compartir...
[HABLANTE 1] (00:00:45): Excelente, te escuchamos...
```

### Archivo JSON:
```json
{
  "metadata": {
    "filename": "reunion.mp3",
    "duration": 930,
    "date_processed": "2025-08-23T14:30:00",
    "total_speakers": 2,
    "language": "es"
  },
  "transcription": [
    {
      "speaker_id": "HABLANTE_1",
      "start_time": 5.0,
      "end_time": 12.0,
      "text": "Buen día a todos, vamos a comenzar la reunión",
      "confidence": 0.95
    }
  ],
  "speakers": {
    "HABLANTE_1": {
      "total_time": 450,
      "segments": 15
    }
  }
}
```

## 🧪 Plan de Pruebas

### Pruebas Unitarias:
1. **AudioProcessor**: Validación de formatos, segmentación
2. **TranscriptionService**: Mocking de API calls, manejo de errores
3. **SpeakerDetection**: Algoritmos de clustering, precisión
4. **OutputFormatter**: Formatos de salida, encoding

### Pruebas de Integración:
1. **Flujo completo** con archivo de prueba
2. **Manejo de errores** de API y red
3. **Rendimiento** con archivos grandes
4. **Formatos de salida** múltiples

## 📈 Consideraciones de Rendimiento

### Optimizaciones:
- **Segmentación inteligente**: Dividir en pausas naturales
- **Procesamiento paralelo**: Múltiples segmentos simultáneos
- **Caché local**: Evitar re-transcripciones
- **Compresión**: Optimizar archivos para API

### Limitaciones de API:
- **Tamaño máximo**: 25MB por archivo
- **Rate limiting**: Máximo requests por minuto
- **Costos**: Monitoreo de uso de API
- **Tiempo de procesamiento**: Archivos largos

## 🔐 Consideraciones de Seguridad

### Manejo de API Keys:
- Variables de entorno para secrets
- Validación de configuración
- No logging de API keys
- Rotación periódica recomendada

### Privacidad de Datos:
- Archivos temporales cifrados
- Limpieza automática de temps
- No almacenamiento permanente en API
- Opción de procesamiento local

## 📋 Lista de Tareas de Implementación

### Sprint 1 - Configuración Básica (Día 1):
- [ ] Configurar estructura de proyecto
- [ ] Instalar dependencias
- [ ] Configurar variables de entorno
- [ ] Crear archivo de configuración

### Sprint 2 - Procesamiento de Audio (Día 1-2):
- [ ] Implementar AudioProcessor
- [ ] Validación de archivos MP3
- [ ] Segmentación de audio
- [ ] Conversión de formatos

### Sprint 3 - Integración con OpenAI (Día 2-3):
- [ ] Implementar TranscriptionService
- [ ] Configurar cliente OpenAI
- [ ] Manejo de errores y reintentos
- [ ] Pruebas con API real

### Sprint 4 - Detección de Hablantes (Día 3-4):
- [ ] Implementar SpeakerDetection
- [ ] Algoritmos de clustering
- [ ] Asignación de etiquetas
- [ ] Validación de resultados

### Sprint 5 - Formateo y Salida (Día 4):
- [ ] Implementar OutputFormatter
- [ ] Formatos TXT, JSON, CSV
- [ ] Timestamps y metadatos
- [ ] Interfaz de línea de comandos

### Sprint 6 - Pruebas y Refinamiento (Día 5):
- [ ] Pruebas unitarias
- [ ] Pruebas de integración
- [ ] Optimización de rendimiento
- [ ] Documentación final

## 🚀 Próximos Pasos

1. **Configurar entorno de desarrollo**
2. **Instalar dependencias necesarias**
3. **Implementar componente básico de transcripción**
4. **Probar con archivo de muestra (reunion.mp3)**
5. **Iterar y mejorar funcionalidades**

## 📚 Recursos y Referencias

- [OpenAI Whisper API Documentation](https://platform.openai.com/docs/guides/speech-to-text)
- [Pydub Documentation](https://pydub.com/)
- [FFmpeg Documentation](https://ffmpeg.org/documentation.html)
- [Python argparse Tutorial](https://docs.python.org/3/tutorial/stdlib.html#command-line-arguments)

---

**Estimación de tiempo total**: 3-5 días de desarrollo
**Complejidad**: Intermedia-Alta
**Dependencias críticas**: OpenAI API Key, FFmpeg instalado
