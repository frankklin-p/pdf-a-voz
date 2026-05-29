#!/usr/bin/env python3
"""
pdf-a-voz — Convertí cualquier PDF al español en un audiolibro con voz IA
Uso:
    python run.py libro.pdf
    python run.py libro.pdf --voz elena
    python run.py libro.pdf --voz tomas --formato mp3
"""

import sys
import argparse
import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("pdf-a-voz")

VOCES = {
    "tomas": "es-AR-TomasNeural",   # Masculino, acento rioplatense
    "elena": "es-AR-ElenaNeural",   # Femenino, acento rioplatense
    "jorge": "es-MX-JorgeNeural",   # Masculino, acento neutro latinoam.
    "dalia": "es-MX-DaliaNeural",   # Femenino, acento neutro latinoam.
    "mateo": "es-UY-MateoNeural",   # Masculino, acento uruguayo
}

BANNER = """
┌─────────────────────────────────────┐
│         pdf-a-voz  🎧               │
│  PDF → Audiolibro con voz IA        │
│  por frankklin-p / Chivos Studio    │
└─────────────────────────────────────┘
"""


def main():
    print(BANNER)

    parser = argparse.ArgumentParser(
        description="Convertí cualquier PDF en un audiolibro con voz de IA en español",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  python run.py libro.pdf
  python run.py libro.pdf --voz elena
  python run.py libro.pdf --voz tomas --formato mp3
  python run.py libro.pdf --capitulo 2

Voces disponibles:
  tomas  — Masculino, acento argentino  (por defecto)
  elena  — Femenino, acento argentino
  jorge  — Masculino, acento neutro latinoamericano
  dalia  — Femenino, acento neutro latinoamericano
  mateo  — Masculino, acento uruguayo
        """
    )

    parser.add_argument("pdf",
        help="Ruta al archivo PDF")
    parser.add_argument("--voz", "-v",
        default="tomas",
        choices=VOCES.keys(),
        help="Voz a usar (default: tomas)")
    parser.add_argument("--formato", "-f",
        default="m4b",
        choices=["m4b", "mp3"],
        help="Formato de salida: m4b (con capítulos) o mp3 (default: m4b)")
    parser.add_argument("--capitulo", "-c",
        type=int, default=None,
        help="Narrar solo ese capítulo (número)")
    parser.add_argument("--salida", "-o",
        default=None,
        help="Carpeta de salida (default: ./output/)")
    parser.add_argument("--velocidad",
        type=float, default=1.0,
        help="Velocidad de narración: 0.8 lento, 1.0 normal, 1.2 rápido")
    parser.add_argument("--listar-capitulos",
        action="store_true",
        help="Solo mostrar los capítulos detectados sin narrar")

    args = parser.parse_args()

    # Validar PDF
    pdf_path = Path(args.pdf)
    if not pdf_path.exists():
        logger.error(f"No se encontró el archivo: {pdf_path}")
        sys.exit(1)
    if pdf_path.suffix.lower() != ".pdf":
        logger.error("El archivo debe ser un PDF.")
        sys.exit(1)

    # Directorio de salida
    output_dir = Path(args.salida) if args.salida else Path("output") / pdf_path.stem
    output_dir.mkdir(parents=True, exist_ok=True)

    voice_id = VOCES[args.voz]
    logger.info(f"PDF:     {pdf_path.name}")
    logger.info(f"Voz:     {args.voz} ({voice_id})")
    logger.info(f"Formato: {args.formato}")
    logger.info(f"Salida:  {output_dir}/")
    print()

    from core.extractor import extract_from_pdf
    from core.tts_edge import narrate_chapters
    from core.packager import pack_m4b, pack_mp3

    # ── Fase 1: Extraer texto ──────────────────────────────────────────────────
    logger.info("📖 Extrayendo texto del PDF...")
    book = extract_from_pdf(pdf_path)
    logger.info(f"   Título:    {book.title}")
    logger.info(f"   Autor:     {book.author}")
    logger.info(f"   Capítulos: {len(book.chapters)}")
    logger.info(f"   Palabras:  {book.total_words:,}")
    logger.info(f"   Duración estimada: ~{book.estimated_minutes:.0f} minutos")
    print()

    # Solo listar capítulos
    if args.listar_capitulos:
        print("Capítulos detectados:")
        for c in book.chapters:
            print(f"  [{c.index:02d}] {c.title}  ({c.word_count} palabras)")
        return

    # Filtrar por capítulo si se especificó
    chapters = book.chapters
    if args.capitulo is not None:
        chapters = [c for c in book.chapters if c.index == args.capitulo]
        if not chapters:
            logger.error(f"Capítulo {args.capitulo} no encontrado. Hay {len(book.chapters)} capítulos.")
            sys.exit(1)

    # ── Fase 2: Narrar ─────────────────────────────────────────────────────────
    logger.info(f"🎙️  Narrando con voz '{args.voz}'...")
    chapter_files = narrate_chapters(
        chapters=chapters,
        voice=voice_id,
        output_dir=output_dir / "capitulos",
        speed=args.velocidad,
    )
    print()

    # ── Fase 3: Empaquetar ─────────────────────────────────────────────────────
    if args.formato == "m4b" and args.capitulo is None:
        logger.info("📦 Empaquetando .m4b con capítulos...")
        final = pack_m4b(chapter_files, book, output_dir)
    else:
        logger.info("📦 Exportando MP3...")
        final = pack_mp3(chapter_files, book, output_dir)

    print()
    logger.info("✅ Listo!")
    logger.info(f"   Archivo: {final}")
    print()


if __name__ == "__main__":
    main()
