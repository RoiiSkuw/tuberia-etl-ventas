import pandas as pd
import sqlite3

con = sqlite3.connect("empresa.db")

nuevas = pd.DataFrame({
    "id_venta": list(range(105, 108)),
    "producto": ["Microfono", "Silla", "Pad"],
    "monto_clp": [40000, 150000, 15000]
})

viejas = pd.read_sql("SELECT id_venta FROM ventas_oficiales", con)["id_venta"]
filtradas = nuevas[~nuevas["id_venta"].isin(viejas)]

print("Nuevas reales:", len(filtradas))

if not filtradas.empty:
    filtradas.to_sql("ventas_oficiales", con, if_exists="append", index=False)
    print("Guardadas OK")
else:
    print("Todo duplicado, no se guardo nada")

print(pd.read_sql("SELECT * FROM ventas_oficiales", con))
con.close()
