import pandas as pd
import sqlite3


conexion = sqlite3.connect("empresa.db")

ventas_lunes = pd.DataFrame({
"id_venta": list(range(101, 104)),
"producto": ["Teclado mecánico", "Mouse gamer", "audifonos"],
"monto_clp": [45000, 25000, 30000]
})
ventas_lunes.to_sql("ventas_oficiales", conexion, if_exists="replace", index=False)
print("---1. LUNES GUARDADO (3 ventas) ---")


ventas_martes = pd.DataFrame({
"id_venta": list(range(104, 106)),
"producto": ["Webcam hd", "Micrófono usb"],
"monto_clp": [3500, 40000]
})
ventas_martes.to_sql("ventas_oficiales", conexion, if_exists="append", index=False)
print("--- 2. MARTES AGREGADO CON APPEND (+2 ventas) ---")


print ("\n--- REPORTE TOTAL ACUMULADO ---")
print(pd.read_sql("SELECT COUNT(*) AS total_ventas, SUM(monto_clp) AS ingresos_totales FROM ventas_oficiales", conexion))


conexion.close()
