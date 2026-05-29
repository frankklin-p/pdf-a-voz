# 🎧 pdf-a-voz

**Convertí cualquier PDF en un audiolibro con voz de IA en español — gratis, sin API keys, sin registro.**

Usa las voces neurales de Microsoft Edge TTS con acento rioplatense. Detecta capítulos automáticamente, genera pausas naturales y exporta en `.m4b` (con capítulos navegables) o `.mp3`.

---

## Demo

```
📖 Extrayendo texto del PDF...
   Título:    La República
   Autor:     Platón
   Capítulos: 10
   Palabras:  120,432
   Duración estimada: ~803 minutos

🎙️  Narrando con voz 'tomas'...
  [01] Libro I — La justicia
  [02] Libro II — El origen del estado
  ...

✅ Listo!
   Archivo: output/La_República/La_República.m4b
```

---

## Instalación

### Mac / Linux

```bash
git clone https://github.com/frankklin-p/pdf-a-voz
cd pdf-a-voz
bash setup.sh
source venv/bin/activate
```

### Windows

```bash
git clone https://github.com/frankklin-p/pdf-a-voz
cd pdf-a-voz
setup.bat
venv\Scripts\activate
```

> **Requisito:** [ffmpeg](https://ffmpeg.org/download.html) instalado en el sistema.
> Mac: `brew install ffmpeg` · Linux: `sudo apt install ffmpeg`

---

## Uso

```bash
# Convertir un PDF completo (voz Tomás por defecto)
python run.py mi-libro.pdf

# Elegir voz
python run.py mi-libro.pdf --voz elena

# Ver los capítulos detectados antes de narrar
python run.py mi-libro.pdf --listar-capitulos

# Narrar solo un capítulo (para probar)
python run.py mi-libro.pdf --capitulo 1

# Exportar como MP3 en vez de M4B
python run.py mi-libro.pdf --formato mp3

# Cambiar velocidad (0.8 = lento, 1.2 = rápido)
python run.py mi-libro.pdf --velocidad 0.9

# Todo junto
python run.py filosofia.pdf --voz tomas --velocidad 0.9 --salida ~/Audiolibros/
```

---

## Voces disponibles

| Código | Nombre | Acento | Género |
|--------|--------|--------|--------|
| `tomas` | Tomás | 🇦🇷 Argentino | Masculino |
| `elena` | Elena | 🇦🇷 Argentino | Femenino |
| `jorge` | Jorge | 🇲🇽 Mexicano (neutro) | Masculino |
| `dalia` | Dalia | 🇲🇽 Mexicano (neutro) | Femenino |
| `mateo` | Mateo | 🇺🇾 Uruguayo | Masculino |

---

## Formatos de salida

| Formato | Descripción | Compatible con |
|---------|-------------|----------------|
| `.m4b`  | Audiolibro con capítulos navegables | Apple Podcasts, VLC, Libro (iPhone) |
| `.mp3`  | Audio simple | Cualquier reproductor |

---

## Cómo funciona

```
PDF
 │
 ├─ Extracción de texto (pdfplumber / pypdf)
 │   Limpieza automática de headers, números de página, ruido
 │   Detección de capítulos por patrones (Capítulo I, Libro II, etc.)
 │
 ├─ Narración (Microsoft Edge TTS — sin costo, sin API key)
 │   SSML con pausas calibradas: puntos, comas, guiones, diálogos
 │   Velocidad -5% por defecto para mayor claridad
 │   Retoma desde donde quedó si se interrumpe
 │
 └─ Empaquetado (ffmpeg)
     .m4b con timestamps de capítulos y metadata embebida
     .mp3 para compatibilidad universal
```

---

## Limitaciones conocidas

- **PDFs escaneados (imágenes):** No funcionan directamente. El texto debe ser digital. Para PDFs escaneados usá un OCR previo como [OCRmyPDF](https://github.com/ocrmypdf/OCRmyPDF).
- **Idioma:** Optimizado para español. Para otros idiomas cambiá la voz directamente en `run.py`.
- **Velocidad:** En CPU sin GPU, un libro de 300 páginas tarda ~15-30 min (depende de la conexión, ya que Edge TTS es cloud).

---

## Estructura del proyecto

```
pdf-a-voz/
├── run.py              ← Punto de entrada
├── setup.sh            ← Instalación Mac/Linux
├── setup.bat           ← Instalación Windows
├── requirements.txt
└── core/
    ├── extractor.py    ← PDF → texto + capítulos
    ├── tts_edge.py     ← Narración con Edge TTS + SSML
    └── packager.py     ← Capítulos → .m4b / .mp3
```

---

## Contribuciones

Issues y PRs bienvenidos. Si encontrás un tipo de PDF que no detecta bien los capítulos, abrí un issue con el patrón y lo agregamos.

---

## Licencia

MIT — libre para uso personal y comercial.

---

Hecho con ❤️ por [frankklin-p](https://github.com/frankklin-p) · [Chivos Studio](https://github.com/frankklin-p)
