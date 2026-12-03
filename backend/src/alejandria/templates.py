from typing import Literal

ExportTemplate = Literal["typst-a5", "epub-sigil", "clasica", "historia", "ensayo", "literatura"]

DEFAULTS = {"pdf": "typst-a5", "epub": "epub-sigil"}
TEMPLATES = {
    "typst-a5": {"name": "Libro A5 · Typst", "font": "DejaVu Serif", "size": "10.5pt",
                 "margin": "20–24 mm", "formats": ["pdf"]},
    "epub-sigil": {"name": "Libro adaptable · Sigil", "font": "Georgia / serif", "size": "1em",
                  "margin": "6% lateral", "formats": ["epub"]},
    "clasica": {"name": "Clásica", "font": "DejaVu Serif", "size": "10.5pt", "margin": "28mm",
                "formats": ["pdf", "epub"]},
    "historia": {"name": "Historia", "font": "DejaVu Serif", "size": "11pt", "margin": "25mm",
                 "formats": ["pdf", "epub"]},
    "ensayo": {"name": "Ensayo académico", "font": "DejaVu Sans", "size": "10pt", "margin": "26mm",
               "formats": ["pdf", "epub"]},
    "literatura": {"name": "Literatura", "font": "DejaVu Serif", "size": "11.5pt", "margin": "31mm",
                   "formats": ["pdf", "epub"]},
}
