# TranscriptorAudio 🎙️

Aplicación en Python para transcribir archivos de audio a texto con detección automática de hablantes utilizando OpenAI Whisper API.

## 📋 Descripción

TranscriptorAudio es una herramienta completa para la transcripción automática de archivos de audio que permite:
- Convertir audio a texto con alta precisión
- Identificar y separar diferentes hablantes automáticamente
- Generar reportes en múltiples formatos
- Procesar archivos de cualquier tamaño de forma eficiente

## ✨ Características

- 🎵 **Transcripción de alta calidad** usando OpenAI Whisper
- 👥 **Detección automática de hablantes** con clustering inteligente
- ⏰ **Timestamps precisos** para cada intervención
- 📄 **Múltiples formatos de salida**: TXT, JSON, CSV, Summary
- 🔄 **Procesamiento de archivos grandes** con segmentación automática
- 💰 **Estimación de costos** antes del procesamiento
- 🌍 **Soporte multiidioma** con detección automática
- 📊 **Estadísticas detalladas** por hablante
- 🧹 **Limpieza automática** de archivos temporales

## 🛠️ Instalación

### Prerrequisitos

1. **Python 3.8 o superior**
2. **FFmpeg** (para procesamiento de audio)
   ```bash
   # macOS
   brew install ffmpeg
   
   # Ubuntu/Debian
   sudo apt update && sudo apt install ffmpeg
   
   # Windows
   # Descargar desde https://ffmpeg.org/download.html
   ```
3. **API Key de OpenAI** - [Obtener aquí](https://platform.openai.com/api-keys)

### Configuración

1. **Clonar el repositorio**:
   ```bash
   git clone <url-del-repositorio>
   cd TranscriptorAudio
   ```

2. **Instalar dependencias**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configurar variables de entorno**:
   ```bash
   # Copiar el archivo de ejemplo
   cp .env.example .env
   
   # Editar .env y agregar tu API key de OpenAI
   nano .env
   ```

4. **Verificar configuración**:
   ```bash
   python -c "import openai, pydub; print('✅ Dependencias instaladas correctamente')"
   ```

## 🚀 Uso

### Uso Básico

```bash
# Transcribir un archivo de audio
python main.py --input archivo_audio.mp3

# Ejemplo con archivo específico
python main.py --input reunion.mp3
```

### Opciones Avanzadas

```bash
# Especificar número de hablantes esperados
python main.py --input reunion.mp3 --speakers 3

# Múltiples formatos de salida
python main.py --input reunion.mp3 --format txt json csv summary

# Especificar idioma
python main.py --input reunion.mp3 --language es

# Directorio de salida personalizado
python main.py --input reunion.mp3 --output ./transcripciones

# Modo detallado (debugging)
python main.py --input reunion.mp3 --verbose
```

### Parámetros Disponibles

| Parámetro | Descripción | Ejemplo |
|-----------|-------------|---------|
| `--input`, `-i` | Archivo de audio de entrada (obligatorio) | `--input audio.mp3` |
| `--output`, `-o` | Directorio de salida | `--output ./resultados` |
| `--format`, `-f` | Formatos de salida disponibles | `--format txt json csv` |
| `--speakers`, `-s` | Número esperado de hablantes | `--speakers 3` |
| `--max-speakers` | Máximo número de hablantes a detectar | `--max-speakers 5` |
| `--language`, `-l` | Código de idioma (es, en, fr, etc.) | `--language es` |
| `--verbose`, `-v` | Activar logging detallado | `--verbose` |

## 📊 Formatos de Salida

### 1. Formato TXT (Legible)
```
=== TRANSCRIPCIÓN DE AUDIO ===
Archivo: reunion.mp3
Duración: 15:30
Hablantes detectados: 2

[HABLANTE_1] (00:00:05): Buen día a todos, vamos a comenzar la reunión...
[HABLANTE_2] (00:00:15): Perfecto, tengo algunas actualizaciones que compartir...
```
```

### 2. Formato JSON (Estructurado)
```json
{
  "metadata": {
    "source_file": "reunion.mp3",
    "duration_seconds": 930,
    "speakers_detected": 2,
    "language": "es"
  },
  "transcription": {
    "full_text": "Texto completo de la transcripción...",
    "speakers_detected": 2
  },
  "conversation": [
    {
      "speaker": "HABLANTE_1",
      "start_time": 5.0,
      "end_time": 12.0,
      "text": "Buen día a todos..."
    }
  ]
}
```

### 3. Formato CSV (Análisis)
```csv
segment_id,speaker,start_time,end_time,duration,text,word_count
1,HABLANTE_1,0.0,5.2,5.2,"Buen día a todos",4
2,HABLANTE_2,5.5,10.8,5.3,"Perfecto, gracias",2
```

### 4. Resumen Ejecutivo
```
RESUMEN EJECUTIVO - TRANSCRIPCIÓN DE AUDIO

Archivo: reunion.mp3
Duración total: 15m 30s
Hablantes detectados: 2

HABLANTE_1:
  - Tiempo de habla: 8m 45s
  - Porcentaje: 56.5%
  - Intervenciones: 15
  - Palabras por minuto: 145
```

## 📁 Estructura del Proyecto

```
TranscriptorAudio/
├── .env.example                 # Plantilla de variables de entorno
├── .gitignore                   # Archivos ignorados por Git
├── requirements.txt             # Dependencias de Python
├── main.py                      # Archivo principal de la aplicación
├── PLAN_DESARROLLO.md           # Documentación del desarrollo
├── README.md                    # Este archivo
├── src/                         # Código fuente
│   ├── __init__.py
│   ├── audio_processor.py       # Procesamiento de audio
│   ├── transcription_service.py # Servicio de transcripción con Whisper
│   ├── speaker_detection.py     # Algoritmos de detección de hablantes
│   └── output_formatter.py      # Formateo de resultados
├── output/                      # Archivos de salida generados
├── temp/                        # Archivos temporales (limpieza automática)
└── tests/                       # Pruebas unitarias
```

## 💡 Casos de Uso

### 1. Transcripción de Reuniones
```bash
python main.py --input reunion_equipo.mp3 --speakers 4 --format txt summary
```

### 2. Análisis de Entrevistas
```bash
python main.py --input entrevista.mp3 --speakers 2 --format json csv
```

### 3. Transcripción de Conferencias
```bash
python main.py --input conferencia.mp3 --language es --max-speakers 6
```

### 4. Análisis de Podcasts
```bash
python main.py --input podcast_episodio.mp3 --format txt json --verbose
```

## 🔧 Configuración Avanzada

### Variables de Entorno (.env)

Crea un archivo `.env` basado en `.env.example`:

```bash
# OpenAI API Key (requerida)
OPENAI_SECRET_KEY=tu-api-key-aqui

# Configuración opcional
MAX_SEGMENT_SIZE=20                     # Tamaño máximo de segmento en MB
OUTPUT_FORMAT=txt                       # Formato por defecto de salida
```

**⚠️ Importante**: Nunca subas tu archivo `.env` al repositorio. Está incluido en `.gitignore` por seguridad.

### Personalización de Parámetros

Puedes modificar los parámetros por defecto editando los archivos en `src/`:

- **AudioProcessor**: Ajustar calidad de audio y segmentación
- **TranscriptionService**: Configurar parámetros de Whisper
- **SpeakerDetection**: Ajustar algoritmos de clustering
- **OutputFormatter**: Personalizar formatos de salida

## 📈 Rendimiento y Costos

### Limitaciones de OpenAI Whisper
- **Tamaño máximo por archivo**: 25 MB
- **Costo**: $0.006 USD por minuto de audio
- **Formatos soportados**: MP3, MP4, MPEG, MPGA, M4A, WAV, WEBM

### Optimizaciones Implementadas
- ✅ Segmentación automática de archivos grandes
- ✅ Compresión y optimización de audio
- ✅ Procesamiento en lotes eficiente
- ✅ Limpieza automática de archivos temporales

### Estimación de Costos
```bash
# Ejemplo: archivo de 60 minutos
# Costo = 60 minutos × $0.006/minuto = $0.36 USD
```

## 🐛 Solución de Problemas

### Error: "FFmpeg not found"
```bash
# Instalar FFmpeg
brew install ffmpeg  # macOS
sudo apt install ffmpeg  # Linux
```

### Error: "OpenAI API key not found"
```bash
# Verificar que el archivo .env existe y contiene tu API key:
OPENAI_SECRET_KEY=sk-proj-tu-api-key-real-aqui

# Asegúrate de que el archivo .env esté en el directorio raíz del proyecto
```

### Error: "File too large"
```bash
# El archivo se segmenta automáticamente
# Si persiste el error, reducir MAX_SEGMENT_SIZE en .env
```

### Calidad de detección de hablantes baja
```bash
# Probar especificando el número de hablantes
python main.py --input audio.mp3 --speakers 3

# O aumentar el máximo número de hablantes
python main.py --input audio.mp3 --max-speakers 8
```

## 📚 Ejemplos Adicionales

### Procesamiento por Lotes
```bash
# Crear script para múltiples archivos
for file in *.mp3; do
    python main.py --input "$file" --format txt json
done
```

### Integración con Scripts
```python
from src.transcription_service import TranscriptionService
from src.audio_processor import AudioProcessor

# Usar componentes individualmente
processor = AudioProcessor()
transcriber = TranscriptionService()

# Tu código personalizado aquí...
```

## � Seguridad y Privacidad

- **Datos sensibles**: El archivo `.env` contiene tu API key y nunca debe ser subido al repositorio
- **Archivos de audio**: Se procesan localmente, solo el audio se envía a OpenAI para transcripción
- **Limpieza automática**: Los archivos temporales se eliminan automáticamente
- **Logs**: Revisa los logs para asegurar que no contienen información sensible

## 📊 Formatos de Audio Soportados

| Formato | Extensión | Soporte |
|---------|-----------|---------|
| MP3 | `.mp3` | ✅ Completo |
| MP4 | `.mp4` | ✅ Solo audio |
| WAV | `.wav` | ✅ Completo |
| M4A | `.m4a` | ✅ Completo |
| FLAC | `.flac` | ✅ Completo |
| AAC | `.aac` | ✅ Completo |
| OGG | `.ogg` | ✅ Completo |

## �🚀 Inicio Rápido

1. **Clona el repositorio**
2. **Instala las dependencias**: `pip install -r requirements.txt`
3. **Configura tu API key**: Copia `.env.example` a `.env` y completa tu API key de OpenAI
4. **Ejecuta tu primera transcripción**:
   ```bash
   python main.py --input tu_archivo.mp3 --verbose
   ```

## 🤝 Contribuir

1. Fork del proyecto
2. Crear branch para nueva funcionalidad (`git checkout -b feature/AmazingFeature`)
3. Commit de cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push al branch (`git push origin feature/AmazingFeature`)
5. Crear Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT - ver el archivo [LICENSE](LICENSE) para más detalles.

---

## 🆘 Soporte y Contacto

Para reportar problemas o solicitar nuevas funcionalidades:
1. Revisar la [sección de solución de problemas](#-solución-de-problemas)
2. Verificar los logs en `transcriptor_audio.log`
3. Crear un [issue](../../issues) con detalles del problema

---

**¡Listo para transcribir! 🎉**

Prueba con tu archivo de audio:
```bash
python main.py --input tu_audio.mp3 --verbose
```
