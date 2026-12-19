import os, re, glob, json, base64, shutil, sqlite3
from difflib import get_close_matches
import pandas as pd
from datetime import datetime

ini = datetime.now()
cfg = json.load(open("pln_pip.json", encoding="utf-8"))
ll = cfg["llaves_de_paso"]
cin, cout = cfg["carpeta_entrada"], cfg["carpeta_salida"]

todos = list()
for ext in ("*.csv", "*.txt", "*.xlsx", "*.xls", "*.json", "*.parquet"):
    todos.extend(glob.glob(f"{cin}/{ext}"))
archs = sorted(r for r in todos if not os.path.basename(r).startswith(("limpio_", "rechazos_", "consolidado_", "reporte_")))
if not archs: print("Sin archivos nuevos."); exit()

DOMS = ("gmail.com", "hotmail.com", "outlook.com", "yahoo.com", "icloud.com", "empresa.cl")
def fix_mail(v):
    if pd.isnull(v): return None
    s = str(v).strip().lower().replace(" ", "")
    if "@" in s:
        u, d = s.split("@")[0], s.split("@")[-1]
        c = get_close_matches(d, DOMS, n=1, cutoff=0.7)
        return f"{u}@{c[0] if c else d}"
    m = re.match(r"^([a-z0-9._%+-]+?)(gmail\.com|gmal\.com|hotmail\.com|hotail\.com|outlook\.com|outlok\.com|yahoo\.com|icloud\.com|empresa\.cl)$", s)
    if m and len(m.group(1)) >= 2:
        c = get_close_matches(m.group(2), DOMS, n=1, cutoff=0.7)
        if c: return f"{m.group(1)}@{c[0]}"
    return s

def fix_b64(v):
    s = str(v).strip()
    if len(s) >= 4 and len(s) % 4 == 0 and re.match(r"^[A-Za-z0-9+/]+={0,2}$", s):
        try:
            d = base64.b64decode(s).decode("utf-8").strip()
            if re.match(r"^-?\d+(\.\d+)?$", d): return float(d) if "." in d else int(d)
        except Exception: pass
    return v

def fix_fecha(v):
    if pd.isnull(v): return None
    s = re.sub(r'[/.\\-]+', '/', str(v).strip())
    dig = re.sub(r'\D', '', s)
    if '/' not in s and len(dig) in (8, 7, 6):
        s = f"{dig[:2]}/{dig[2:4]}/{dig[4:]}" if len(dig)==8 else (f"0{dig[0]}/{dig[1:3]}/{dig[3:]}" if len(dig)==7 else f"{dig[:2]}/{dig[2:4]}/20{dig[4:]}")
    dt = pd.to_datetime(s, format="%Y/%m/%d", errors="coerce") if re.match(r"^\d{4}/\d{1,2}/\d{1,2}$", s) else pd.to_datetime(s, dayfirst=True, errors="coerce")
    return dt.strftime("%d/%m/%Y") if pd.notnull(dt) else "INVALIDA"

con = sqlite3.connect("empresa.db")
tl, tr = 0, 0
for r in archs:
    b = os.path.splitext(os.path.basename(r))[0]
    df = pd.read_excel(r) if r.endswith((".xlsx", ".xls")) else pd.read_csv(r, sep=None, engine="python")
    df.columns = [re.sub(r'[^a-z0-9_]', '', c.strip().lower().replace(" ", "_")) for c in df.columns]
    clave, rechs, ren = df.columns[0], list(), dict()
    for c in df.columns:
        if not pd.api.types.is_numeric_dtype(df[c]) and df[c].dropna().astype(str).head(20).str.endswith("=").mean() > 0.3:
            df[c] = pd.to_numeric(df[c].apply(fix_b64), errors="ignore")
        if any(p in c for p in ("fecha", "date", "dia")):
            s = df[c].astype(str).str.strip().str.replace(r"[/.\\-]+", "/", regex=True); s = s.str.replace(r"^(\d{1,2})(\d{2})(\d{4})$", r"\1/\2/\3", regex=True); df[c] = pd.to_datetime(s, dayfirst=True, format="mixed", errors="coerce").dt.strftime("%d/%m/%Y").fillna("INVALIDA")
            mal = df[df[c] == "INVALIDA"].copy()
            if not mal.empty: mal["motivo"] = "Fecha invalida"; rechs.append(mal); df = df[df[c] != "INVALIDA"]
            ren[c] = f"{c}_(dd_mm_aaaa)"; continue
        if not pd.api.types.is_numeric_dtype(df[c]):
            if any(p in c for p in ("correo", "email", "mail")):
                df[c] = df[c].apply(fix_mail)
                mal = df[df[c].notnull() & ~df[c].str.match(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$", na=False)].copy()
                if not mal.empty: mal["motivo"] = "Correo invalido"; rechs.append(mal); df = df[df[c].isnull() | df[c].str.match(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$", na=False)]
                continue
            if df[c].dropna().astype(str).str.match(r"^[\$\€]?\s*-?\d[\d.,]*$").mean() > 0.6:
                df[c] = pd.to_numeric(df[c].astype(str).str.replace(r"[\$\€\s.]", "", regex=True), errors="coerce"); continue
            df[c] = df[c].apply(lambda x: re.sub(r'\s+', ' ', str(x)).strip().capitalize() if pd.notnull(x) else None)
    c_num = df.select_dtypes(include=("number",)).columns
    if len(c_num) > 0:
        cond = (df[c_num] <= 0).any(axis=1)
        mal = df[cond].copy()
        if not mal.empty: mal["motivo"] = "Numero <= 0"; rechs.append(mal); df = df[~cond]
    dups = df[df.duplicated(subset=(clave,), keep="first")].copy()
    if not dups.empty: dups["motivo"] = "Duplicado"; rechs.append(dups); df = df.drop_duplicates(subset=(clave,), keep="first")
    df = df.sort_values(by=clave).rename(columns=ren)
    e = pd.concat(rechs, ignore_index=True) if rechs else pd.DataFrame()
    tl += len(df); tr += len(e)
    df.to_sql(f"tabla_{b}", con, if_exists="replace", index=False)
    with pd.ExcelWriter(f"{cout}/limpio_{b}.xlsx", engine="openpyxl") as w:
        df.to_excel(w, index=False, sheet_name="Datos")
        ws = w.sheets["Datos"]
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = max(len(str(cell.value or "")) for cell in col) + 5
    if not e.empty: e.to_excel(f"{cout}/rechazos_{b}.xlsx", index=False)
    os.makedirs("procesados", exist_ok=True); shutil.move(r, f"procesados/{datetime.now():%Y%m%d_%H%M%S}_{os.path.basename(r)}")

con.close()
msg = f"UNIVERSAL PRO OK: {len(archs)} archivos | {tl} limpias | {tr} rechazadas en {(datetime.now()-ini).total_seconds():.2f}s"
open("actividad.log", "a").write(msg + "\n"); print(msg)
