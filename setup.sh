#!/bin/bash
# setup.sh — Instalación en Mac / Linux
# Ejecutar una sola vez: bash setup.sh

set -e

echo ""
echo "┌─────────────────────────────────────┐"
echo "│         pdf-a-voz  🎧  setup        │"
echo "└─────────────────────────────────────┘"
echo ""

# ── Python ────────────────────────────────────────────────────────────────────
if ! command -v python3 &>/dev/null; then
    echo "❌ Python 3 no encontrado. Instalalo desde https://python.org"
    exit 1
fi
echo "✓ Python $(python3 --version)"

# ── ffmpeg ────────────────────────────────────────────────────────────────────
if ! command -v ffmpeg &>/dev/null && ! [ -f /opt/homebrew/bin/ffmpeg ]; then
    echo "Instalando ffmpeg..."
    if command -v brew &>/dev/null || [ -f /opt/homebrew/bin/brew ]; then
        /opt/homebrew/bin/brew install ffmpeg
    elif command -v apt &>/dev/null; then
        sudo apt update && sudo apt install -y ffmpeg
    else
        echo "⚠️  Instalá ffmpeg manualmente: https://ffmpeg.org/download.html"
    fi
else
    echo "✓ ffmpeg disponible"
fi

# ── Entorno virtual ───────────────────────────────────────────────────────────
if [ ! -d "venv" ]; then
    echo "Creando entorno virtual..."
    python3 -m venv venv
fi
source venv/bin/activate

# ── Dependencias ──────────────────────────────────────────────────────────────
echo "Instalando dependencias Python..."
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "✓ Dependencias instaladas"

echo ""
echo "┌─────────────────────────────────────────────────────┐"
echo "│  ✅  Setup completo                                  │"
echo "│                                                     │"
echo "│  Activá el entorno:                                 │"
echo "│    source venv/bin/activate                         │"
echo "│                                                     │"
echo "│  Convertí tu primer PDF:                            │"
echo "│    python run.py mi-libro.pdf                       │"
echo "│    python run.py mi-libro.pdf --voz elena           │"
echo "└─────────────────────────────────────────────────────┘"
echo ""
