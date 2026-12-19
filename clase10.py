import os
import shutil
import sqlite3
import pandas as pd
from datetime import datetime

def registrar_log(mensaje):
    ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open("actividad.log", "a") as log:
        log.write(f"{ahora} - {mensaje}\n")

archivo_entrada = "/sdcard/Download/ventas_dia.csv"
carpeta_procesados = "procesados"

try:
    df = pd.read_csv(archivo_entrada)
    df["producto"] = df["producto"].str.strip().str.capitalize()
    df = df[(df["monto_clp"] > 0) & (df["producto"].notnull())]

    con = sqlite3.connect("empresa.db")
    viejas = pd.read_sql("SELECT id_venta FROM ventas_oficiales", con)["id_venta"]
    nuevas = df[~df["id_venta"].isin(viejas)]

    if not nuevas.empty:
        nuevas.to_sql("ventas_oficiales", con, if_exists="append", index=False)

    sql = "SELECT producto, COUNT(*) AS unidades, SUM(monto_clp) AS total_clp FROM ventas_oficiales GROUP BY producto ORDER BY total_clp DESC"
    reporte = pd.read_sql(sql, con)
    con.close()

    reporte.to_excel("/sdcard/Download/reporte_ejecutivo.xlsx", index=False)

    os.makedirs(carpeta_procesados, exist_ok=True)
    sello_tiempo = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = f"{carpeta_procesados}/ventas_{sello_tiempo}.csv"
    shutil.move(archivo_entrada, destino)

    registrar_log(f"PRODUCCION OK: {len(nuevas)} ventas nuevas. Archivado en {destino}")
    print("Ciclo completo: Excel generado en Descargas y CSV movido a 'procesados/'.")

except Exception as error:
    registrar_log(f"ERROR: {error}")
    print("Fallo controlado. Revisa actividad.log")
