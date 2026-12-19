import pandas as pd
import sqlite3
from datetime import datetime

con = sqlite3.connect("empresa.db")

sql = """
SELECT producto, COUNT(*) AS unidades, SUM(monto_clp) AS total_clp
FROM ventas_oficiales
GROUP BY producto
ORDER BY total_clp DESC
"""
reporte = pd.read_sql(sql, con)
con.close()

reporte.to_csv("/sdcard/Download/reporte_ejecutivo.csv", index=False)

ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
with open("actividad.log", "a") as log:
    log.write(f"{ahora} - Reporte exportado OK ({len(reporte)} productos)\n")

print("Reporte guardado en Descargas y Log actualizado.")
