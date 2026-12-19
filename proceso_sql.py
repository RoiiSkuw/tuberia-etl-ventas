import sqlite3
import pandas as pd

con = sqlite3.connect("empresa.db")
cur = con.cursor()

# Capa 1: Lista única sin montos nulos ordenada cronológicamente
cur.execute("DROP TABLE IF EXISTS unica_limpia_fecha")
cur.execute("""
CREATE TABLE unica_limpia_fecha AS
SELECT * FROM tabla_clientes_5000_caos
WHERE monto_clp IS NOT NULL
ORDER BY substr("fecha_alta_(dd_mm_aaaa)", 7, 4) || '-' ||
         substr("fecha_alta_(dd_mm_aaaa)", 4, 2) || '-' ||
         substr("fecha_alta_(dd_mm_aaaa)", 1, 2) ASC
""")

# Capa 2: Tabla reducida agrupada por cliente
cur.execute("DROP TABLE IF EXISTS lista_reducida_clientes")
cur.execute("""
CREATE TABLE lista_reducida_clientes AS
SELECT
    nombre,
    COUNT(*) AS cantidad_filas_validas,
    SUM(monto_clp) AS monto_total_clp,
    ROUND(AVG(monto_clp), 0) AS promedio_por_compra_clp,
    MIN("fecha_alta_(dd_mm_aaaa)") AS primera_fecha,
    MAX("fecha_alta_(dd_mm_aaaa)") AS ultima_fecha
FROM unica_limpia_fecha
GROUP BY nombre
ORDER BY monto_total_clp DESC
""")
con.commit()

df = pd.read_sql("SELECT * FROM lista_reducida_clientes", con)
con.close()

reales = df[df["nombre"] != "Duplicado masivo"]
df["nombre"] = df["nombre"].replace("Duplicado masivo", "Duplicado masivo (Excluido del total)")

fila_total = pd.DataFrame([{
    "nombre": "TOTAL GENERAL (SOLO REALES)",
    "cantidad_filas_validas": reales["cantidad_filas_validas"].sum(),
    "monto_total_clp": reales["monto_total_clp"].sum(),
    "promedio_por_compra_clp": round(reales["monto_total_clp"].sum() / reales["cantidad_filas_validas"].sum(), 0),
    "primera_fecha": reales["primera_fecha"].min(),
    "ultima_fecha": reales["ultima_fecha"].max()
}])

df_final = pd.concat([df, fila_total], ignore_index=True)
with pd.ExcelWriter("/sdcard/Download/lista_reducida_clientes.xlsx", engine="openpyxl") as w:
    df_final.to_excel(w, index=False, sheet_name="Lista_Reducida")
    ws = w.sheets["Lista_Reducida"]
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = max(len(str(c.value or "")) for c in col) + 5

print("Proceso SQL completado y exportado.")
