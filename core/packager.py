"""
packager.py — Empaqueta los capítulos narrados en .m4b (con capítulos) o .mp3
"""

import subprocess
import tempfile
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def pack_m4b(chapter_files: list[Path], book, output_dir: Path) -> Path:
    """Une todos los capítulos en un .m4b con metadata y marcas de capítulo."""
    ffmpeg = _find_ffmpeg()
    ffprobe = ffmpeg.replace("ffmpeg", "ffprobe")

    safe_title = _safe_name(book.title)
    output_path = output_dir / f"{safe_title}.m4b"

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        # 1. Concatenar todos los capítulos a un WAV intermedio
        listfile = tmpdir / "list.txt"
        listfile.write_text(
            "\n".join(f"file '{f.resolve()}'" for f in chapter_files)
        )
        merged = tmpdir / "merged.wav"
        subprocess.run(
            [ffmpeg, "-y", "-f", "concat", "-safe", "0",
             "-i", str(listfile), "-c", "copy", str(merged)],
            capture_output=True, check=True,
        )

        # 2. Obtener duraciones para los timestamps de capítulos
        durations = [_get_duration(ffprobe, f) for f in chapter_files]

        # 3. Escribir metadata de capítulos
        meta_file = tmpdir / "meta.txt"
        _write_chapter_meta(meta_file, book, durations)

        # 4. Convertir a .m4b con metadata embebida
        subprocess.run(
            [ffmpeg, "-y",
             "-i", str(merged),
             "-i", str(meta_file),
             "-map_metadata", "1",
             "-map_chapters", "1",
             "-c:a", "aac", "-b:a", "64k",
             "-metadata", f"title={book.title}",
             "-metadata", f"artist={book.author}",
             "-metadata", f"album={book.title}",
             "-metadata", "genre=Audiobook",
             str(output_path)],
            capture_output=True, check=True,
        )

    size_mb = output_path.stat().st_size // 1024 // 1024
    logger.info(f"M4B generado: {output_path.name} ({size_mb} MB)")
    return output_path


def pack_mp3(chapter_files: list[Path], book, output_dir: Path) -> Path:
    """Une todos los capítulos en un único MP3."""
    ffmpeg = _find_ffmpeg()
    safe_title = _safe_name(book.title)
    dest = output_dir / f"{safe_title}.mp3"

    if len(chapter_files) == 1:
        import shutil
        if not chapter_files[0].exists():
            raise FileNotFoundError(f"Capítulo no encontrado: {chapter_files[0]}")
        shutil.copy2(str(chapter_files[0]), str(dest))
        if not dest.exists():
            raise RuntimeError(f"No se pudo copiar a {dest}")
        return dest

    output_path = output_dir / f"{safe_title}.mp3"
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        for p in chapter_files:
            f.write(f"file '{p.resolve()}'\n")
        listfile = f.name

    subprocess.run(
        [ffmpeg, "-y", "-f", "concat", "-safe", "0",
         "-i", listfile, "-c", "copy", str(output_path)],
        capture_output=True, check=True,
    )
    import os
    os.unlink(listfile)

    size_mb = output_path.stat().st_size // 1024 // 1024
    logger.info(f"MP3 generado: {output_path.name} ({size_mb} MB)")
    return output_path


def _write_chapter_meta(meta_file: Path, book, durations: list[float]):
    lines = [
        ";FFMETADATA1",
        f"title={book.title}",
        f"artist={book.author}",
        f"album={book.title}",
        "genre=Audiobook",
        "",
    ]
    current_ms = 0
    for chapter, dur in zip(book.chapters, durations):
        start_ms = int(current_ms * 1000)
        end_ms   = int((current_ms + dur) * 1000)
        lines += [
            "[CHAPTER]", "TIMEBASE=1/1000",
            f"START={start_ms}", f"END={end_ms}",
            f"title={chapter.title}", "",
        ]
        current_ms += dur
    meta_file.write_text("\n".join(lines), encoding="utf-8")


def _get_duration(ffprobe: str, audio_path: Path) -> float:
    try:
        r = subprocess.run(
            [ffprobe, "-v", "quiet", "-show_entries",
             "format=duration", "-of", "csv=p=0", str(audio_path)],
            capture_output=True, text=True,
        )
        return float(r.stdout.strip() or "0")
    except Exception:
        return 0.0


def _find_ffmpeg() -> str:
    import shutil as sh
    found = sh.which("ffmpeg")
    if found:
        return found
    for path in ["/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg", "/usr/bin/ffmpeg"]:
        if Path(path).exists():
            return path
    raise FileNotFoundError(
        "ffmpeg no encontrado.\n"
        "  Mac:   brew install ffmpeg\n"
        "  Linux: sudo apt install ffmpeg"
    )


def _safe_name(name: str) -> str:
    import re
    safe = re.sub(r"[^\w\s-]", "", name, flags=re.UNICODE)
    return re.sub(r"[\s-]+", "_", safe)[:80]
