# Manga Normalizer

Herramienta desarrollada en Python para normalizar archivos de manga en formato **CBZ**, preparándolos para una correcta visualización y organización en **Kobo** y **Calibre**.

Permite agregar portadas personalizadas, generar metadatos `ComicInfo.xml`, convertir imágenes WebP a JPEG y organizar automáticamente los capítulos de cada manga.

## Características

- **Procesamiento por lotes:** procesa automáticamente todos los archivos `.cbz` de una carpeta, incluyendo subcarpetas.
- **Portada personalizada:** incorpora una portada al inicio de cada capítulo para mejorar su reconocimiento en Kobo y Calibre.
- **Metadatos automáticos:** genera un archivo `ComicInfo.xml` con información del manga.
- **Conversión WebP a JPEG:** convierte imágenes WebP a JPG para mejorar la compatibilidad.
- **Orden natural:** organiza correctamente los capítulos y las páginas (Cap. 2 antes que Cap. 10).
- **Organización automática:** crea una carpeta de salida con el nombre del manga y conserva la estructura de subcarpetas original.
- **Integridad de archivos:** verifica que cada CBZ generado sea un archivo ZIP válido.
- **Interfaz gráfica:** permite configurar y ejecutar el proceso sin utilizar comandos.
- **Procesamiento seguro:** los archivos originales nunca se modifican.

## Requisitos

- Windows 10/11.
- Python 3.10 o superior.
- Pillow.

## Instalación

1. Clonar o descargar el repositorio.
2. Abrir una terminal en la carpeta del proyecto.
3. Instalar las dependencias:

```bash
py -m pip install -r requirements.txt
```

Si todavía no existe un archivo `requirements.txt`, instalar Pillow directamente:

```bash
py -m pip install Pillow
```

## Uso

### Interfaz gráfica (recomendado)

Ejecutar:

```bash
py normalizar_manga.py --gui
```

La aplicación permite configurar los siguientes parámetros:

| Campo | Descripción |
|---|---|
| Carpeta del manga | Directorio que contiene los capítulos CBZ originales. |
| Carpeta de salida | Directorio donde se guardarán los archivos normalizados. |
| Portada | Imagen que se incorporará al inicio de cada capítulo. |
| Título | Nombre de la serie o manga. |
| Autor | Nombre del autor o ilustrador. |
| Calidad JPEG | Calidad de conversión de imágenes WebP (1-100). |

Una vez completados los campos, presionar **INICIAR NORMALIZACIÓN**.

La aplicación mostrará una barra de progreso y un registro individual de los capítulos procesados.

### Línea de comandos (CLI)

También es posible ejecutar el normalizador sin utilizar la interfaz gráfica:

```bash
py normalizar_manga.py ^
  --input "C:\Manga\Originales" ^
  --output "C:\Manga\Normalizados" ^
  --title "Nombre del Manga" ^
  --author "Nombre del Autor" ^
  --cover "C:\Manga\portada.jpg"
```

Parámetros disponibles:

| Parámetro | Obligatorio | Descripción |
|---|---|---|
| `--input` | Sí | Carpeta de entrada con los CBZ originales. |
| `--output` | Sí | Carpeta raíz de destino. |
| `--title` | Sí | Título del manga. |
| `--author` | Sí | Autor del manga. |
| `--cover` | Sí | Ruta de la imagen de portada. |
| `--quality` | No | Calidad JPEG para imágenes WebP (predeterminado: 92). |

## Estructura de salida

El normalizador crea automáticamente una carpeta con el nombre del manga dentro del directorio de salida.

Ejemplo:

```text
Manga/
├── Originales/
│   ├── Cap. 01.cbz
│   ├── Cap. 02.cbz
│   └── Cap. 03.cbz
│
└── Normalizados/
    └── Nombre del Manga/
        ├── Cap. 01.cbz
        ├── Cap. 02.cbz
        └── Cap. 03.cbz
```

Cada archivo CBZ generado contiene:

```text
Cap. 01.cbz
├── ComicInfo.xml
├── 00000000_cover.jpg
├── 001.jpg
├── 002.jpg
├── 003.jpg
└── ...
```

La estructura interna puede conservar los nombres y subdirectorios originales de las imágenes.

## Metadatos ComicInfo.xml

Se genera automáticamente un archivo `ComicInfo.xml` para cada capítulo.

Los campos incorporados son:

| Campo | Contenido |
|---|---|
| `Title` | Título del manga y número de capítulo. |
| `Series` | Nombre de la serie. |
| `Genre` | Manga y nombre de la serie. |
| `Writer` | Autor del manga, si fue proporcionado. |
| `Number` | Número de capítulo extraído del nombre del archivo. |
| `PageCount` | Cantidad total de imágenes, incluyendo la portada. |
| `Pages` | Clasificación de las páginas y portada. |

La primera imagen se identifica como `FrontCover` y el resto como `Story`.

Estos metadatos permiten mejorar la identificación y organización de los archivos en Calibre y lectores compatibles.

## Conversión de imágenes

El normalizador admite las siguientes extensiones:

- `.jpg`
- `.jpeg`
- `.png`
- `.webp`

Las imágenes WebP se convierten automáticamente a JPEG utilizando Pillow.

La conversión:
- Utiliza calidad 92 por defecto.
- Permite configurar la calidad entre 1 y 100.
- Optimiza el archivo JPEG generado.
- Convierte las transparencias a un fondo blanco.

Las imágenes JPG, JPEG y PNG se conservan en su formato original.

La portada seleccionada siempre se convierte a JPEG.

## Seguridad e integridad

El proceso contempla varias medidas para evitar problemas durante la normalización:

- Los archivos originales permanecen intactos.
- Se descartan rutas inseguras dentro de los archivos CBZ.
- Se reemplazan los metadatos `ComicInfo.xml` anteriores para evitar duplicados.
- Los archivos temporales se verifican antes de reemplazar el archivo de destino.
- Se comprueba la integridad del ZIP generado.
- Los capítulos con errores se registran individualmente sin interrumpir el procesamiento de los restantes.

**Importante:** si se vuelve a ejecutar el normalizador utilizando el mismo directorio de salida, los archivos de destino existentes pueden ser reemplazados.

## Tecnologías utilizadas

- **Python:** lógica principal y procesamiento de archivos.
- **Pillow:** procesamiento y conversión de imágenes.
- **Tkinter:** interfaz gráfica.
- **Zipfile:** lectura y generación de archivos CBZ.
- **ElementTree:** generación de metadatos XML.
- **Argparse:** configuración de parámetros desde la línea de comandos.

## Objetivo del proyecto

Simplificar la preparación de bibliotecas de manga descargadas en formato CBZ, especialmente aquellas que contienen imágenes WebP, nombres de archivo desordenados o metadatos incompletos.

El resultado es una colección organizada, con portadas y metadatos consistentes, lista para importar en Calibre y transferir a Kobo.

---

**Manga Normalizer** · Python · Kobo · Calibre
