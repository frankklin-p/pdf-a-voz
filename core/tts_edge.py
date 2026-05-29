"""
tts_edge.py — Narración con Microsoft Edge TTS (gratis, sin API key).
Voces neurales de alta calidad en español con acento rioplatense.
"""

import re
import asyncio
import logging
import shutil
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)


def narrate_chapters(
    chapters: list,
    voice: str,
    output_dir: Path,
    speed: float = 1.0,
) -> list[Path]:
    """
    Narra una lista de capítulos y retorna los paths a los .mp3 generados.
    Reutiliza capítulos ya narrados (resume si se interrumpe).
    """
    try:
        import edge_tts
    except ImportError:
        raise ImportError(
            "Instalá edge-tts:\n"
            "  pip install edge-tts"
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    chapter_files = []

    for chapter in chapters:
        mp3_path = output_dir / f"cap_{chapter.index:03d}.mp3"

        if mp3_path.exists() and mp3_path.stat().st_size > 0:
            logger.info(f"  [{chapter.index:02d}] {chapter.title} (ya narrado, saltando)")
            chapter_files.append(mp3_path)
            continue

        logger.info(f"  [{chapter.index:02d}] Narrando: {chapter.title}  ({chapter.word_count} palabras)")

        asyncio.run(_narrate_chapter(chapter.text, voice, speed, mp3_path))
        chapter_files.append(mp3_path)

    return chapter_files


async def _narrate_chapter(text: str, voice: str, speed: float, output_path: Path):
    """Narra un capítulo completo dividiéndolo en chunks si es necesario."""
    import edge_tts

    chunks = _split_chunks(text, max_chars=4500)
    chunk_files = []

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        for j, chunk in enumerate(chunks):
            dest = tmpdir / f"chunk_{j:04d}.mp3"
            ssml = _build_ssml(chunk, voice, speed)
            comm = edge_tts.Communicate(ssml, voice)
            await comm.save(str(dest))
            chunk_files.append(dest)

        if len(chunk_files) == 1:
            shutil.copy(str(chunk_files[0]), str(output_path))
        else:
            _concat_mp3(chunk_files, output_path)


def _build_ssml(text: str, voice: str, speed: float = 1.0) -> str:
    """
    Construye SSML con pausas y prosody natural para audiolibros.
    Las pausas están calibradas para que el oyente pueda procesar el contenido.
    """
    # Calcular rate como porcentaje relativo a la velocidad normal
    rate_pct = int((speed - 1.0) * 100)
    rate_str = f"{rate_pct:+d}%" if rate_pct != 0 else "-5%"
    if speed == 1.0:
        rate_str = "-5%"  # Por defecto, 5% más lento para mayor claridad

    # Escapar XML
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = text.replace('"', "&quot;").replace("'", "&apos;")

    # Párrafos reales → pausa larga (el extractor ya unió las líneas partidas)
    text = re.sub(r'\n\n+',      '<break time="800ms"/> ', text)
    # Saltos simples residuales → solo espacio (NO pausa, son artefactos del PDF)
    text = re.sub(r'\n',         ' ', text)
    # Insertar pausas según puntuación
    text = re.sub(r'\.\s+',      '.<break time="500ms"/> ', text)
    text = re.sub(r',\s+',       ',<break time="180ms"/> ', text)
    text = re.sub(r';\s+',       ';<break time="300ms"/> ', text)
    text = re.sub(r':\s+',       ':<break time="250ms"/> ', text)
    text = re.sub(r'—\s*',       '<break time="300ms"/>— ', text)
    text = re.sub(r'\.\.\.\s*',  '...<break time="600ms"/> ', text)
    text = re.sub(r'¿\s*',       '<break time="200ms"/>¿', text)
    text = re.sub(r'¡\s*',       '<break time="200ms"/>¡', text)

    return f'''<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="es-AR">
  <voice name="{voice}">
    <prosody rate="{rate_str}" pitch="-1%">
      {text}
    </prosody>
  </voice>
</speak>'''


def _split_chunks(text: str, max_chars: int = 4500) -> list[str]:
    """Divide el texto en chunks respetando oraciones completas."""
    if len(text) <= max_chars:
        return [text]
    chunks = []
    while text:
        if len(text) <= max_chars:
            chunks.append(text)
            break
        cut = text.rfind(".", 0, max_chars)
        if cut == -1:
            cut = max_chars
        chunks.append(text[:cut + 1].strip())
        text = text[cut + 1:].strip()
    return chunks


def _concat_mp3(files: list[Path], output: Path):
    """Concatena múltiples MP3 con ffmpeg."""
    ffmpeg = _find_ffmpeg()
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        for p in files:
            f.write(f"file '{p.resolve()}'\n")
        listfile = f.name
    import subprocess
    subprocess.run(
        [ffmpeg, "-y", "-f", "concat", "-safe", "0",
         "-i", listfile, "-c", "copy", str(output)],
        capture_output=True, check=True,
    )
    import os
    os.unlink(listfile)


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
        "  Linux: sudo apt install ffmpeg\n"
        "  Win:   https://ffmpeg.org/download.html"
    )
