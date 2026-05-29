@echo off
REM setup.bat — Instalación en Windows
REM Ejecutar una sola vez: setup.bat

echo.
echo ┌─────────────────────────────────────┐
echo │         pdf-a-voz  setup  (Windows) │
echo └─────────────────────────────────────┘
echo.

REM Verificar Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python no encontrado.
    echo Descargalo desde https://python.org ^(marcá "Add to PATH"^)
    pause
    exit /b 1
)

REM Crear entorno virtual
if not exist venv (
    echo Creando entorno virtual...
    python -m venv venv
)

REM Activar e instalar
call venv\Scripts\activate.bat
echo Instalando dependencias...
pip install --upgrade pip -q
pip install -r requirements.txt -q

echo.
echo ┌─────────────────────────────────────────────────────┐
echo │  OK  Setup completo                                 │
echo │                                                     │
echo │  IMPORTANTE: Instalá ffmpeg para Windows            │
echo │  https://ffmpeg.org/download.html                   │
echo │  ^(descomprimí y agregá al PATH^)                     │
echo │                                                     │
echo │  Usalo así:                                         │
echo │    venv\Scripts\activate                            │
echo │    python run.py mi-libro.pdf                       │
echo │    python run.py mi-libro.pdf --voz elena           │
echo └─────────────────────────────────────────────────────┘
echo.
pause
