# Arquitectura ETL Configurable y Modelado SQL (maq_ing.py)

Tuberia de Ingenieria de Datos agnostica al esquema y gobernada por metadatos (JSON), disenada para ingestar, limpiar, auditar y modelar datos tabulares en SQL y Excel.

## Componentes del Proyecto
1. pln_pip.json: Tablero de control con interruptores booleanos (true/false) para activar reglas sin tocar el codigo.
2. maq_ing.py: Motor universal multi-formato (.csv, .xlsx, .xls, .json, .parquet) con inferencia por contenido:
   - Decodificacion automatica de valores numericos ocultos en Base64.
   - Reparacion inteligente de correos electronicos (Fuzzy Matching) y auditoria de invalidos.
   - Estandarizacion de fechas latinoamericanas (dd/mm/aaaa) y limpieza de monedas ($).
   - Separacion de registros limpios, exportacion de rechazos con motivo, archivado historico y logs.
3. proceso_sql.py: Modelado en capas SQLite (filtrado de nulos, orden cronologico y agrupacion GROUP BY con calculo de Total General excluyendo registros de auditoria).

## Rendimiento Comprobado
- Procesamiento, decodificacion Base64, reparacion de correos y carga en SQL de 5.000 registros en ~1 segundo mediante operaciones vectorizadas en Pandas.
