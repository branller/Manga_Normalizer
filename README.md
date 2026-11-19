# Manga Normalizer

Herramienta multiplataforma desarrollada en Python para normalizar archivos de manga en formato **CBZ**, preparándolos para su organización y lectura en **Kobo** y **Calibre**.

Permite incorporar una portada personalizada, generar metadatos `ComicInfo.xml`, convertir imágenes WebP a JPEG y procesar múltiples capítulos automáticamente.

## Características

- **Procesamiento por lotes:** procesa todos los archivos `.cbz` de una carpeta, incluyendo subcarpetas.
- **Portada personalizada:** incorpora una portada al inicio de cada capítulo.
- **Metadatos automáticos:** genera un archivo `ComicInfo.xml` para cada CBZ.
- **Conversión WebP a JPEG:** convierte imágenes WebP a JPG con calidad configurable.
- **Orden natural:** ordena correctamente nombres como `Cap. 2` y `Cap. 10`.
- **Organización automática:** crea una carpeta con el nombre del manga y conserva la estructura de subcarpetas.
- **Interfaz gráfica:** permite configurar y ejecutar el proceso sin utilizar comandos.
- **Línea de comandos:** permite ejecutar el procesamiento desde una terminal.
- **Multiplataforma:** compatible con Windows, Linux y macOS.
- **Procesamiento seguro:** los archivos originales no se modifican y los CBZ generados se verifican antes de guardarse.

## Requisitos

- Python 3.10 o superior.
- Pillow.
- Para utilizar la interfaz gráfica: Tkinter.
- Para abrir la carpeta de salida desde la interfaz:
  - Windows: explorador de archivos del sistema.
  - Linux: `xdg-open`.
  - macOS: `open`.

## Instalación

### Windows

Instalar Python y luego, desde la carpeta del proyecto, ejecutar:

```powershell
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
```

Si la instalación de Python no incluye Tkinter, instalar una distribución que lo incluya.

### Linux (Ubuntu/Debian)

Instalar Python, Tkinter y las herramientas necesarias:

```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv python3-tk
```

Crear el entorno virtual e instalar las dependencias:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

Para utilizar el botón **Abrir salida**, también debe estar disponible `xdg-open` (normalmente incluido en entornos de escritorio Linux).

### macOS

Con Python 3 instalado, desde la carpeta del proyecto:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

La disponibilidad de Tkinter depende de la distribución de Python instalada.

## Uso

### Interfaz gráfica (recomendado)

Windows:

```powershell
py normalizar_manga.py --gui
```

Linux y macOS:

```bash
python3 normalizar_manga.py --gui
```

La aplicación permite configurar:

| Campo | Descripción |
|---|---|
| Carpeta del manga | Directorio que contiene los capítulos CBZ originales. |
| Carpeta de salida | Directorio raíz donde se guardarán los archivos normalizados. |
| Portada | Imagen que se incorporará al inicio de cada capítulo. |
| Título | Nombre de la serie o manga. |
| Autor | Nombre del autor. |
| Calidad JPEG | Calidad de conversión de imágenes WebP, entre 1 y 100. |

Una vez completados los campos, presionar **INICIAR NORMALIZACIÓN**. La aplicación mostrará una barra de progreso y un registro individual de los capítulos procesados.

El botón **Abrir salida** abre la carpeta utilizando el explorador predeterminado del sistema operativo.

### Línea de comandos (CLI)

Windows:

```powershell
py normalizar_manga.py --input "C:\Manga\Originales" --output "C:\Manga\Normalizados" --title "Nombre del Manga" --author "Nombre del Autor" --cover "C:\Manga\portada.jpg"
```

Linux y macOS:

```bash
python3 normalizar_manga.py \
  --input "./Manga/Originales" \
  --output "./Manga/Normalizados" \
  --title "Nombre del Manga" \
  --author "Nombre del Autor" \
  --cover "./Manga/portada.jpg"
```

#### Parámetros disponibles

| Parámetro | Obligatorio | Descripción |
|---|---|---|
| `--input` | Sí | Carpeta de entrada con los CBZ originales. |
| `--output` | Sí | Carpeta raíz de destino. |
| `--title` | Sí | Título del manga. |
| `--author` | Sí | Autor del manga. Puede contener espacios. |
| `--cover` | Sí | Ruta de la imagen de portada (JPG, PNG o WebP). |
| `--quality` | No | Calidad JPEG para imágenes WebP. Valor predeterminado: `92`; rango: `1-100`. |

## Estructura de salida

El normalizador crea una carpeta con el título del manga dentro del directorio de salida y conserva las subcarpetas presentes en el origen.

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

Cada CBZ generado contiene una estructura similar a esta:

```text
Cap. 01.cbz
├── ComicInfo.xml
├── 00000000_cover.jpg
├── 001.jpg
├── 002.jpg
├── 003.jpg
└── ...
```

Los nombres originales de las imágenes se conservan, salvo las imágenes WebP, que pasan a tener extensión `.jpg`.

## Metadatos ComicInfo.xml

Se genera un `ComicInfo.xml` nuevo para cada capítulo con los siguientes campos:

| Campo | Contenido |
|---|---|
| `Title` | Título del manga y número de capítulo. |
| `Series` | Nombre de la serie. |
| `Genre` | Etiquetas `Manga` y nombre de la serie. |
| `Writer` | Autor, si fue proporcionado. |
| `Number` | Primer número detectado en el nombre del archivo CBZ. |
| `PageCount` | Cantidad total de imágenes, incluida la portada. |
| `Pages` | Clasificación de las imágenes como portada o páginas de historia. |

La portada agregada se identifica como `FrontCover` y las demás imágenes como `Story`.

## Conversión de imágenes

El programa reconoce imágenes con las siguientes extensiones:

- `.jpg`
- `.jpeg`
- `.png`
- `.webp`

Las imágenes WebP se convierten a JPEG mediante Pillow. La conversión utiliza calidad `92` por defecto, configurable mediante la interfaz o el parámetro `--quality`.

Las transparencias se aplanan sobre un fondo blanco. Las imágenes JPG, JPEG y PNG de los capítulos se conservan en su formato original. La portada seleccionada siempre se convierte a JPEG.

## Seguridad e integridad

- Los archivos CBZ originales no se modifican.
- Se descartan rutas inseguras dentro de los archivos comprimidos.
- Se reemplaza cualquier `ComicInfo.xml` anterior para evitar metadatos duplicados.
- Los archivos se escriben primero en un archivo temporal.
- Se verifica la integridad del ZIP generado antes de reemplazar el archivo de destino.
- Si un capítulo falla, el error se registra y el procesamiento continúa con los demás.

**Importante:** si se vuelve a ejecutar el normalizador con el mismo directorio de salida, los archivos de destino existentes pueden ser reemplazados.

## Tecnologías utilizadas

- **Python:** lógica principal y procesamiento de archivos.
- **Pillow:** procesamiento y conversión de imágenes.
- **Tkinter:** interfaz gráfica.
- **Zipfile:** lectura y generación de archivos CBZ.
- **ElementTree:** generación de metadatos XML.
- **Argparse:** configuración de parámetros desde la línea de comandos.
- **Subprocess / os:** apertura de carpetas según el sistema operativo.

## Compatibilidad

| Sistema operativo | CLI | Interfaz gráfica |
|---|---:|---:|
| Windows 10/11 | Sí | Sí, con Tkinter |
| Linux | Sí | Sí, con Tkinter y entorno gráfico |
| macOS | Sí | Sí, con Tkinter |

La interfaz gráfica requiere un entorno de escritorio. En Linux, la acción **Abrir salida** utiliza `xdg-open`; en macOS utiliza `open`; y en Windows utiliza `os.startfile()`.

---

**Manga Normalizer** · Python · CBZ · Kobo · Calibre
