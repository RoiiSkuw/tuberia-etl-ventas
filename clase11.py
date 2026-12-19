import os
import glob
import shutil
import sqlite3
import pandas as pd
from datetime import datetime

def registrar_log(mensaje):
    ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open("actividad.log", "a") as log:
        log.write(f"{ahora} - {mensaje}\n")

archivos = glob.glob("/sdcard/Download/ventas_*.csv")

if not archivos:
    print("No hay archivos pendientes en Descargas.")
    registrar_log("AVISO: Sin archivos nuevos para procesar.")
else:
    con = sqlite3.connect("empresa.db")
    os.makedirs("procesados", exist_ok=True)
    total_nuevas = 0

    for ruta in archivos:
        df = pd.read_csv(ruta)
        if not {"id_venta", "producto", "monto_clp"}.issubset(df.columns):
            registrar_log(f"OMITIDO: {os.path.basename(ruta)} sin columnas validas.")
            continue

        df["producto"] = df["producto"].str.strip().str.capitalize()
        df = df[(df["monto_clp"] > 0) & (df["producto"].notnull())]

        viejas = pd.read_sql("SELECT id_venta FROM ventas_oficiales", con)["id_venta"]
        nuevas = df[~df["id_venta"].isin(viejas)]

        if not nuevas.empty:
            nuevas.to_sql("ventas_oficiales", con, if_exists="append", index=False)
            total_nuevas += len(nuevas)

        nombre_orig = os.path.basename(ruta)
        sello = datetime.now().strftime("%Y%m%d_%H%M%S")
        shutil.move(ruta, f"procesados/{sello}_{nombre_orig}")

    sql = "SELECT producto, COUNT(*) AS unidades, SUM(monto_clp) AS total_clp FROM ventas_oficiales GROUP BY producto ORDER BY total_clp DESC"
    reporte = pd.read_sql(sql, con)
    con.close()

    reporte.to_excel("/sdcard/Download/reporte_ejecutivo.xlsx", index=False)
    registrar_log(f"LOTE OK: {len(archivos)} archivos procesados, {total_nuevas} ventas nuevas.")
    print(f"Listo: Se procesaron {len(archivos)} archivos y se cargaron {total_nuevas} ventas nuevas.")
