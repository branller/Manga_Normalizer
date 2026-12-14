   #!/usr/bin/env python3

from __future__ import annotations

import argparse
import io
import os
import platform
import re
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath
from typing import Iterable
import xml.etree.ElementTree as ET

try:
    from PIL import Image
except ImportError:
    print("Falta Pillow. Instalalo con: py -m pip install Pillow", file=sys.stderr)
    raise SystemExit(2)


SUPPORTED_IMAGES = {".jpg", ".jpeg", ".png", ".webp"}
WEBP_EXTENSIONS = {".webp"}


def natural_key(value: str) -> list[object]:
    return [
        int(part) if part.isdigit() else part.casefold()
        for part in re.split(r"(\d+)", value)
    ]


def image_to_jpeg(data: bytes, quality: int = 92) -> bytes:
    with Image.open(io.BytesIO(data)) as source:
        image = source.copy()
        if image.mode in ("RGBA", "LA") or (
            image.mode == "P" and "transparency" in image.info
        ):
            rgba = image.convert("RGBA")
            background = Image.new("RGB", rgba.size, "white")
            background.paste(rgba, mask=rgba.getchannel("A"))
            image = background
        else:
            image = image.convert("RGB")

        output = io.BytesIO()
        image.save(output, format="JPEG", quality=quality, optimize=True)
        return output.getvalue()


def load_cover(cover_path: Path) -> bytes:
    if not cover_path.is_file():
        raise FileNotFoundError(f"No se encontró la portada: {cover_path}")
    return image_to_jpeg(cover_path.read_bytes())


def chapter_number(filename: str) -> str:
    match = re.search(r"\d+(?:[.,]\d+)?", filename)
    return match.group(0).replace(",", ".") if match else ""


def make_comic_info(
    title: str,
    author: str,
    chapter: str,
    page_names: list[str],
) -> bytes:
    root = ET.Element("ComicInfo")
    # Title identifica este archivo/capítulo; Series identifica el manga.
    chapter_label = f"Cap. {chapter}" if chapter else "Capítulo"
    ET.SubElement(root, "Title").text = f"{title} - {chapter_label}"
    ET.SubElement(root, "Series").text = title
    # ComicInfo Genre se importa como etiquetas en Calibre.
    # KoboTouch puede convertir esas etiquetas en colecciones del dispositivo.
    ET.SubElement(root, "Genre").text = f"Manga, {title}"
    if author:
        # ComicInfo usa Writer como campo estándar para el autor/guionista.
        ET.SubElement(root, "Writer").text = author
    if chapter:
        ET.SubElement(root, "Number").text = chapter

    ET.SubElement(root, "PageCount").text = str(len(page_names))
    pages = ET.SubElement(root, "Pages")

    for index, name in enumerate(page_names):
        page_type = "FrontCover" if index == 0 else "Story"
        ET.SubElement(
            pages,
            "Page",
            Image=str(index),
            Type=page_type,
        )

    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def safe_archive_name(name: str) -> str:
    """Normaliza separadores y descarta rutas absolutas o entradas inseguras."""
    path = PurePosixPath(name.replace("\\", "/"))
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"Ruta insegura dentro del CBZ: {name}")
    return str(path)


def process_cbz(
    source: Path,
    destination: Path,
    title: str,
    author: str,
    cover_jpeg: bytes | None,
    quality: int,
) -> tuple[int, int]:
    image_entries: list[tuple[str, bytes]] = []
    other_entries: list[tuple[str, bytes]] = []
    webp_count = 0

    with zipfile.ZipFile(source, "r") as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue

            name = safe_archive_name(info.filename)
            lower_name = name.casefold()

            # Se reemplaza el ComicInfo previo para evitar metadatos duplicados.
            if PurePosixPath(name).name.casefold() == "comicinfo.xml":
                continue

            data = archive.read(info.filename)
            suffix = PurePosixPath(name).suffix.casefold()

            if suffix in SUPPORTED_IMAGES:
                if suffix in WEBP_EXTENSIONS:
                    data = image_to_jpeg(data, quality=quality)
                    name = str(PurePosixPath(name).with_suffix(".jpg"))
                    webp_count += 1
                image_entries.append((name, data))
            else:
                other_entries.append((name, data))

    if not image_entries:
        raise ValueError("El CBZ no contiene imágenes JPG, PNG o WebP reconocibles.")

    image_entries.sort(key=lambda item: natural_key(item[0]))

    # Si no se indicó una portada externa, usar la primera imagen del CBZ.
    if cover_jpeg is None:
        cover_jpeg = image_to_jpeg(image_entries[0][1], quality=quality)

    cover_name = "00000000_cover.jpg"
    existing_names = {name.casefold() for name, _ in image_entries}
    if cover_name.casefold() in existing_names:
        image_entries = [
            (name, data)
            for name, data in image_entries
            if name.casefold() != cover_name.casefold()
        ]

    final_images = [(cover_name, cover_jpeg)] + image_entries
    page_names = [name for name, _ in final_images]
    comic_info = make_comic_info(
        title=title,
        author=author,
        chapter=chapter_number(source.stem),
        page_names=page_names,
    )

    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_destination = destination.with_suffix(destination.suffix + ".tmp")

    try:
        with zipfile.ZipFile(
            temp_destination,
            "w",
            compression=zipfile.ZIP_DEFLATED,
            compresslevel=6,
        ) as output:
            output.writestr("ComicInfo.xml", comic_info)
            for name, data in final_images:
                output.writestr(name, data)
            for name, data in other_entries:
                if name.casefold() not in {n.casefold() for n in page_names}:
                    output.writestr(name, data)

        with zipfile.ZipFile(temp_destination, "r") as check:
            bad_file = check.testzip()
            if bad_file:
                raise zipfile.BadZipFile(f"Error al verificar {bad_file}")

        temp_destination.replace(destination)
    except Exception:
        temp_destination.unlink(missing_ok=True)
        raise

    return len(image_entries), webp_count


def find_cbz(input_dir: Path, output_dir: Path) -> Iterable[Path]:
    output_resolved = output_dir.resolve()
    for path in input_dir.rglob("*"):
        if not path.is_file() or path.suffix.casefold() != ".cbz":
            continue
        try:
            path.resolve().relative_to(output_resolved)
            continue
        except ValueError:
            pass
        yield path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Normaliza CBZ, agrega metadatos y una portada para Kobo."
    )
    parser.add_argument("--input", required=True, type=Path, help="Carpeta con CBZ originales.")
    parser.add_argument("--output", required=True, type=Path, help="Carpeta raíz de salida.")
    parser.add_argument("--title", required=True, help="Título/serie del manga.")
    parser.add_argument("--author", required=True, help="Autor del manga (usar comillas si tiene espacios).")
    parser.add_argument("--cover", type=Path, help="Imagen de portada opcional (JPG, PNG o WebP). Si se omite, usa la primera imagen de cada CBZ.")
    parser.add_argument("--quality", type=int, default=92, help="Calidad JPEG para WebP (1-100; predeterminado: 92).")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    input_dir = args.input.expanduser().resolve()
    output_root = args.output.expanduser().resolve()
    title = args.title.strip()
    author = args.author.strip()

    if not input_dir.is_dir():
        print(f"La carpeta de entrada no existe: {input_dir}", file=sys.stderr)
        return 2
    if not title:
        print("El título no puede estar vacío.", file=sys.stderr)
        return 2
    if not 1 <= args.quality <= 100:
        print("--quality debe estar entre 1 y 100.", file=sys.stderr)
        return 2

    try:
        cover_jpeg = (
            load_cover(args.cover.expanduser().resolve())
            if args.cover
            else None
        )
    except Exception as error:
        print(f"No se pudo cargar la portada: {error}", file=sys.stderr)
        return 2

    manga_output = output_root / title
    sources = sorted(find_cbz(input_dir, manga_output), key=lambda p: natural_key(str(p.relative_to(input_dir))))

    if not sources:
        print(f"No se encontraron archivos .cbz en: {input_dir}")
        return 0

    print(f"Manga: {title}")
    print(f"CBZ encontrados: {len(sources)}")
    print(f"Salida: {manga_output}")
    print()

    success = 0
    failures = 0

    for source in sources:
        relative = source.relative_to(input_dir)
        destination = manga_output / relative
        try:
            image_count, converted = process_cbz(
                source=source,
                destination=destination,
                title=title,
                author=author,
                cover_jpeg=cover_jpeg,
                quality=args.quality,
            )
            success += 1
            print(
                f"[OK] {relative} | {image_count} páginas | "
                f"{converted} WebP convertidas"
            )
        except Exception as error:
            failures += 1
            print(f"[ERROR] {relative}: {error}", file=sys.stderr)

    print()
    print(f"Finalizado: {success} correcto(s), {failures} error(es).")
    print("Los archivos originales no fueron modificados.")
    return 1 if failures else 0


def open_directory(path: Path) -> None:
    """Abre un directorio usando el explorador disponible en cada sistema."""
    system = platform.system()

    if system == "Windows":
        os.startfile(str(path))  # type: ignore[attr-defined]
    elif system == "Darwin":
        subprocess.Popen(["open", str(path)])
    elif system == "Linux":
        subprocess.Popen(["xdg-open", str(path)])
    else:
        raise OSError(f"Sistema operativo no compatible: {system}")


def gui_main() -> int:
    """Interfaz gráfica sencilla basada en Tkinter."""
    import threading
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title("Manga Normalizer")
    root.geometry("760x650")
    root.minsize(680, 600)

    input_var = tk.StringVar()
    output_var = tk.StringVar()
    title_var = tk.StringVar()
    author_var = tk.StringVar()
    cover_var = tk.StringVar()
    quality_var = tk.IntVar(value=92)
    status_var = tk.StringVar(value="Listo para procesar.")

    def add_path_row(parent, label, variable, command):
        frame = ttk.Frame(parent)
        frame.pack(fill="x", pady=5)
        ttk.Label(frame, text=label, width=18).pack(side="left")
        ttk.Entry(frame, textvariable=variable).pack(
            side="left", fill="x", expand=True, padx=(0, 8)
        )
        ttk.Button(frame, text="Examinar...", command=command).pack(side="right")

    def choose_input():
        selected = filedialog.askdirectory(title="Seleccionar carpeta del manga")
        if selected:
            input_var.set(selected)
            if not title_var.get().strip():
                title_var.set(Path(selected).name)

    def choose_output():
        selected = filedialog.askdirectory(title="Seleccionar carpeta de salida")
        if selected:
            output_var.set(selected)

    def choose_cover():
        selected = filedialog.askopenfilename(
            title="Seleccionar portada",
            filetypes=[
                ("Imágenes", "*.jpg *.jpeg *.png *.webp"),
                ("Todos los archivos", "*.*"),
            ],
        )
        if selected:
            cover_var.set(selected)

    outer = ttk.Frame(root, padding=16)
    outer.pack(fill="both", expand=True)

    ttk.Label(
        outer, text="Manga Normalizer", font=("Segoe UI", 17, "bold")
    ).pack(anchor="w")
    ttk.Label(
        outer,
        text="Prepara CBZ con metadatos ComicInfo, portada y etiquetas para Calibre/Kobo. Si no elegís una portada, usa la primera imagen de cada CBZ. Los originales no se modifican.",
    ).pack(anchor="w", pady=(0, 14))

    paths = ttk.LabelFrame(outer, text="Carpetas y archivos", padding=10)
    paths.pack(fill="x")
    add_path_row(paths, "Carpeta del manga:", input_var, choose_input)
    add_path_row(paths, "Carpeta de salida:", output_var, choose_output)
    add_path_row(paths, "Portada:", cover_var, choose_cover)

    metadata = ttk.LabelFrame(outer, text="Metadatos", padding=10)
    metadata.pack(fill="x", pady=12)

    for label, variable in (("Título:", title_var), ("Autor:", author_var)):
        row = ttk.Frame(metadata)
        row.pack(fill="x", pady=4)
        ttk.Label(row, text=label, width=18).pack(side="left")
        ttk.Entry(row, textvariable=variable).pack(
            side="left", fill="x", expand=True
        )

    quality_row = ttk.Frame(metadata)
    quality_row.pack(fill="x", pady=4)
    ttk.Label(quality_row, text="Calidad JPEG:", width=18).pack(side="left")
    ttk.Spinbox(
        quality_row, from_=1, to=100, textvariable=quality_var, width=8
    ).pack(side="left")
    ttk.Label(
        quality_row, text="(se aplica solamente a imágenes WebP convertidas)"
    ).pack(side="left", padx=8)

    bottom = ttk.Frame(outer)
    bottom.pack(fill="x", pady=(4, 10))

    def open_output():
        output_root = Path(output_var.get().strip()).expanduser()
        title = title_var.get().strip()
        target = output_root / title

        if target.is_dir():
            directory = target
        elif output_root.is_dir():
            directory = output_root
        else:
            messagebox.showinfo(
                "Carpeta no encontrada",
                "Todavía no existe la carpeta de salida.",
            )
            return

        try:
            open_directory(directory)
        except OSError as error:
            messagebox.showerror(
                "No se pudo abrir la carpeta",
                f"No fue posible abrir la carpeta seleccionada:\n{error}",
            )

    ttk.Button(bottom, text="Abrir salida", command=open_output).pack(side="left")
    process_button = ttk.Button(
        bottom, text="INICIAR NORMALIZACIÓN", command=lambda: start_processing()
    )
    process_button.pack(side="right", ipadx=18, ipady=7)

    progress_frame = ttk.LabelFrame(outer, text="Progreso", padding=10)
    progress_frame.pack(fill="both", expand=True)
    progress = ttk.Progressbar(progress_frame, mode="determinate")
    progress.pack(fill="x", pady=(0, 8))
    ttk.Label(progress_frame, textvariable=status_var).pack(anchor="w")

    log = tk.Text(progress_frame, height=9, wrap="word", state="disabled")
    log.pack(fill="both", expand=True, pady=(8, 0))

    def write_log(message: str):
        log.configure(state="normal")
        log.insert("end", message + "\n")
        log.see("end")
        log.configure(state="disabled")

    def set_busy(busy: bool):
        process_button.configure(state="disabled" if busy else "normal")

    def start_processing():
        input_dir = Path(input_var.get().strip()).expanduser()
        output_root = Path(output_var.get().strip()).expanduser()
        title = title_var.get().strip()
        author = author_var.get().strip()
        cover_text = cover_var.get().strip()
        cover_path = Path(cover_text).expanduser() if cover_text else None

        if not input_dir.is_dir():
            messagebox.showerror("Falta la carpeta", "Seleccioná una carpeta válida del manga.")
            return
        if not output_root.is_dir():
            messagebox.showerror("Falta la salida", "Seleccioná una carpeta de salida válida.")
            return
        if not title:
            messagebox.showerror("Falta el título", "Ingresá el título del manga.")
            return
        if cover_path is not None and not cover_path.is_file():
            messagebox.showerror("Portada inválida", "La imagen de portada seleccionada no existe o no es válida.")
            return
        try:
            quality = int(quality_var.get())
            if not 1 <= quality <= 100:
                raise ValueError
            cover_jpeg = load_cover(cover_path) if cover_path is not None else None
        except Exception as error:
            messagebox.showerror("Datos inválidos", f"No se pudo validar la portada o calidad:\n{error}")
            return

        output_dir = output_root / title
        sources = sorted(
            find_cbz(input_dir.resolve(), output_dir.resolve()),
            key=lambda p: natural_key(str(p.relative_to(input_dir.resolve()))),
        )
        if not sources:
            messagebox.showinfo("Sin archivos", "No se encontraron archivos CBZ en la carpeta seleccionada.")
            return

        log.configure(state="normal")
        log.delete("1.0", "end")
        log.configure(state="disabled")
        progress["maximum"] = len(sources)
        progress["value"] = 0
        status_var.set(f"Procesando 0 de {len(sources)} capítulos...")
        set_busy(True)

        def worker():
            ok = 0
            failed = 0
            for index, source in enumerate(sources, start=1):
                relative = source.relative_to(input_dir.resolve())
                destination = output_dir / relative
                try:
                    image_count, converted = process_cbz(
                        source=source,
                        destination=destination,
                        title=title,
                        author=author,
                        cover_jpeg=cover_jpeg,
                        quality=quality,
                    )
                    ok += 1
                    message = (
                        f"[OK] {relative} | {image_count} páginas | "
                        f"{converted} WebP convertidas"
                    )
                except Exception as error:
                    failed += 1
                    message = f"[ERROR] {relative}: {error}"

                root.after(0, write_log, message)
                root.after(0, progress.configure, {"value": index})
                root.after(
                    0,
                    status_var.set,
                    f"Procesando {index} de {len(sources)} capítulos...",
                )

            def finish():
                set_busy(False)
                status_var.set(
                    f"Finalizado: {ok} correcto(s), {failed} error(es)."
                )
                write_log("")
                write_log(f"Resultado: {ok} correcto(s), {failed} error(es).")
                write_log(f"Salida: {output_dir}")
                if failed == 0:
                    messagebox.showinfo(
                        "Proceso terminado",
                        f"Se procesaron {ok} CBZ correctamente.\n\nSalida:\n{output_dir}",
                    )
                else:
                    messagebox.showwarning(
                        "Proceso terminado con errores",
                        f"Correctos: {ok}\nErrores: {failed}\n\nRevisá el registro.",
                    )

            root.after(0, finish)

        threading.Thread(target=worker, daemon=True).start()

    root.mainloop()
    return 0


if __name__ == "__main__":
    if "--gui" in sys.argv:
        sys.argv.remove("--gui")
        raise SystemExit(gui_main())
    raise SystemExit(main())
