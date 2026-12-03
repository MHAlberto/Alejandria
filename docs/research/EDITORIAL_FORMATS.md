# Formatos editoriales

Pandoc convierte Markdown a JSON AST. El publicador compara referencias internas con IDs del AST y asegura que las imágenes se resuelvan dentro del libro. El AST alimenta EPUB 3 con CSS o Typst. EPUBCheck valida la estructura del EPUB. La compilación de Typst verifica que la fuente puede producir un PDF. La aprobación editorial requiere revisar el contenido contra el escaneo.

La pila fija Pandoc 3.6.4 (GPL-2.0-or-later), Typst 0.13.1 (Apache-2.0) y EPUBCheck de Debian 12 (BSD-3-Clause). El manuscrito permite notas al pie de Pandoc, encabezados, citas y referencias por ancla. Los comentarios de procedencia pertenecen a Markdown y se excluyen del texto publicado.

[Pandoc](https://pandoc.org/MANUAL.html) · [Typst](https://typst.app/docs/reference/) · [EPUBCheck](https://github.com/w3c/epubcheck)
