import pandas as pd
import sqlite3

ruta = "/sdcard/Download/jueves.csv"
df = pd.read_csv(ruta)

df["producto"] = df["producto"].str.strip().str.capitalize()
df = df[df["monto_clp"] > 0]

con = sqlite3.connect("empresa.db")
viejas = pd.read_sql("SELECT id_venta FROM ventas_oficiales", con)["id_venta"]
nuevas = df[~df["id_venta"].isin(viejas)]

if not nuevas.empty:
    nuevas.to_sql("ventas_oficiales", con, if_exists="append", index=False)
    print("Ventas agregadas desde Descargas:", len(nuevas))
else:
    print("Sin novedades: el archivo ya fue cargado antes.")

print(pd.read_sql("SELECT * FROM ventas_oficiales", con))
con.close()
