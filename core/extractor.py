"""
extractor.py — Extrae y limpia texto de PDFs, detecta capítulos automáticamente.
"""

import re
import logging
from pathlib import Path
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class Chapter:
    index: int
    title: str
    text: str
    word_count: int = 0

    def __post_init__(self):
        self.word_count = len(self.text.split())


@dataclass
class Book:
    title: str
    author: str
    chapters: list = field(default_factory=list)
    source_path: Path = None

    @property
    def total_words(self):
        return sum(c.word_count for c in self.chapters)

    @property
    def estimated_minutes(self):
        return self.total_words / 150  # ~150 palabras/min narradas


def extract_from_pdf(pdf_path: Path) -> Book:
    """Punto de entrada principal. Prueba pdfplumber primero, pypdf como fallback."""
    try:
        import pdfplumber
        return _extract_pdfplumber(pdf_path)
    except ImportError:
        pass
    try:
        import pypdf
        return _extract_pypdf(pdf_path)
    except ImportError:
        raise ImportError(
            "Instalá al menos una librería de extracción PDF:\n"
            "  pip install pdfplumber\n"
            "  pip install pypdf"
        )


def _extract_pdfplumber(pdf_path: Path) -> Book:
    import pdfplumber
    title, author = _metadata_from_filename(pdf_path)
    full_text = ""

    with pdfplumber.open(pdf_path) as pdf:
        # Intentar leer metadata del PDF
        meta = pdf.metadata or {}
        if meta.get("Title"):
            title = str(meta["Title"]).strip()
        if meta.get("Author"):
            author = str(meta["Author"]).strip()

        for page in pdf.pages:
            full_text += (page.extract_text() or "") + "\n"

    chapters = _split_chapters(full_text)
    logger.info(f"Extraídos {len(chapters)} capítulos | {sum(c.word_count for c in chapters):,} palabras")
    return Book(title=title, author=author, chapters=chapters, source_path=pdf_path)


def _extract_pypdf(pdf_path: Path) -> Book:
    from pypdf import PdfReader
    reader = PdfReader(str(pdf_path))
    meta = reader.metadata or {}
    title  = str(meta.get("/Title",  "")).strip() or pdf_path.stem
    author = str(meta.get("/Author", "")).strip() or "Autor desconocido"
    full_text = "".join(
        (page.extract_text() or "") + "\n" for page in reader.pages
    )
    chapters = _split_chapters(full_text)
    logger.info(f"Extraídos {len(chapters)} capítulos | {sum(c.word_count for c in chapters):,} palabras")
    return Book(title=title, author=author, chapters=chapters, source_path=pdf_path)


# ── Detección de capítulos ─────────────────────────────────────────────────────

CHAPTER_RE = re.compile(
    r"^("
    r"Cap[íi]tulo\s+[\w\d]+[^\n]*"
    r"|CAPÍTULO\s+[\w\d]+[^\n]*"
    r"|Chapter\s+[\w\d]+[^\n]*"
    r"|PARTE\s+[\w\d]+[^\n]*"
    r"|Parte\s+[\w\d]+[^\n]*"
    r"|Libro\s+[\w\d]+[^\n]*"
    r"|[IVXLCDM]+\.\s+[A-ZÁÉÍÓÚ][^\n]{2,60}"
    r"|\d+\.\s+[A-ZÁÉÍÓÚ][^\n]{2,60}"
    r")",
    re.MULTILINE | re.UNICODE,
)


def _split_chapters(text: str) -> list:
    text = _clean_text(text)
    matches = list(CHAPTER_RE.finditer(text))

    if not matches:
        logger.warning("Sin capítulos detectados — dividiendo por bloques")
        return _split_by_size(text, chunk_words=4000)

    chapters = []
    for i, m in enumerate(matches):
        start    = m.start()
        end      = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        title    = m.group(0).strip()
        # Quitar el título del cuerpo — ya está guardado en title
        body_raw = text[start + len(m.group(0)):end].strip()
        body     = _clean_chapter_body(body_raw)
        if len(body.split()) < 40:
            continue
        chapters.append(Chapter(
            index=len(chapters) + 1,
            title=title,
            text=body,
        ))

    return chapters or _split_by_size(text, chunk_words=4000)


def _clean_chapter_body(text: str) -> str:
    """
    Limpia el cuerpo de un capítulo para que el TTS lo lea de forma natural:
    - Une líneas partidas por el PDF en oraciones completas
    - Preserva solo los saltos de párrafo reales (doble salto)
    - Elimina números de página sueltos al inicio de línea
    """
    # Quitar números de página sueltos (líneas con solo dígitos)
    text = re.sub(r"^\s*\d+\s*$", "", text, flags=re.MULTILINE)
    # Unir líneas partidas: si la línea no termina en punto/signo, es corte de renglón
    text = re.sub(r"(?<![.!?])\n(?!\n)", " ", text)
    # Normalizar múltiples espacios
    text = re.sub(r" {2,}", " ", text)
    # Preservar párrafos (doble salto → marcador temporal)
    text = re.sub(r"\n{2,}", "\n\n", text)
    return text.strip()


def _split_by_size(text: str, chunk_words: int = 4000) -> list:
    words  = text.split()
    chunks = []
    for i in range(0, len(words), chunk_words):
        idx = len(chunks) + 1
        chunks.append(Chapter(
            index=idx,
            title=f"Parte {idx}",
            text=" ".join(words[i : i + chunk_words]),
        ))
    return chunks


def _clean_text(text: str) -> str:
    text = re.sub(r"\n\s*\d{1,4}\s*\n", "\n", text)          # números de página
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)              # guiones de corte
    text = re.sub(r" {2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = _remove_repeated_short_lines(text)
    return text.strip()


def _remove_repeated_short_lines(text: str) -> str:
    from collections import Counter
    lines = text.split("\n")
    short = [l.strip() for l in lines if 0 < len(l.strip()) < 60]
    noise = {l for l, n in Counter(short).items() if n > 5}
    return "\n".join(l for l in lines if l.strip() not in noise)


def _metadata_from_filename(pdf_path: Path) -> tuple:
    name   = pdf_path.stem.replace("_", " ").replace("-", " - ")
    parts  = re.split(r"\s*-\s*", name, maxsplit=1)
    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()
    return name.strip(), "Autor desconocido"
