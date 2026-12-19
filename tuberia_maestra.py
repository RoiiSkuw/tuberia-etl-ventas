import pandas as pd
import sqlite3
from datetime import datetime

def registrar_log(mensaje):
    ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open("actividad.log", "a") as log:
        log.write(f"{ahora} - {mensaje}\n")

try:
    df = pd.read_csv("/sdcard/Download/ventas_dia.csv")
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

    reporte.to_csv("/sdcard/Download/reporte_ejecutivo.csv", index=False, encoding="utf-8-sig")
    registrar_log(f"EXITO: {len(nuevas)} ventas nuevas cargadas.")
    print("Tuberia ejecutada con exito.")

except Exception as error:
    registrar_log(f"ERROR: {error}")
    print("Fallo controlado. Revisa actividad.log")
