# ADR 0001 · Cola persistente local

SQLite con WAL y transacciones de escritura cortas permite desplegar API y worker con un volumen compartido. Los trabajos se adquieren con una concesión temporal y pueden recuperarse si el worker cae. Cada página guarda sus resultados progresivamente.
