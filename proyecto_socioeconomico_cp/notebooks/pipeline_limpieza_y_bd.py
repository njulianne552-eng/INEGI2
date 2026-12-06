import os
import sqlite3
import numpy as np
import pandas as pd

# 1. Configuracion de rutas
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XLS_PATH = os.path.join(BASE_DIR, "datos", "API_GC.XPN.TOTL.GD.ZS_DS2_es_excel_v2_3482.xls")
RAW_CSV_PATH = os.path.join(BASE_DIR, "datos", "gasto_pib_mundial_raw.csv")
SCHEMA_PATH = os.path.join(BASE_DIR, "sql", "schema.sql")
DB_PATH = os.path.join(BASE_DIR, "db", "socioeconomico_mundial.sqlite")

# 2. Carga y exploracion inicial
xls = pd.ExcelFile(XLS_PATH)
df_raw = pd.read_excel(xls, sheet_name="Data", skiprows=3)
df_countries = pd.read_excel(xls, sheet_name="Metadata - Countries")
df_raw.to_csv(RAW_CSV_PATH, index=False, encoding="utf-8")

df_csv = pd.read_csv(RAW_CSV_PATH)
print("Dimensiones del CSV crudo:", df_csv.shape)
print("Duplicados por Country Code:", df_csv.duplicated(subset=["Country Code"]).sum())
years = ["2020", "2021", "2022", "2023", "2024", "2025"]
print("Conteo de nulos (2020-2025):\n", df_csv[years].isnull().sum())

# 3. Limpieza, deduplicacion y union con metadatos
df_merged = pd.merge(
    df_csv[["Country Name", "Country Code", "Indicator Name", "Indicator Code"] + years],
    df_countries[["Country Code", "Region", "Income_Group"]],
    on="Country Code",
    how="left"
).drop_duplicates(subset=["Country Code"], keep="first")

df_merged["Country Name"] = df_merged["Country Name"].fillna(df_merged["Country Code"])
df_merged["Region"] = df_merged["Region"].fillna("Agregados regionales / globales")
df_merged["Income_Group"] = df_merged["Income_Group"].fillna("Sin clasificar")

# Transformacion Wide -> Long y normalizacion de tipos
df_long = df_merged.melt(
    id_vars=["Country Code", "Country Name", "Region", "Income_Group", "Indicator Code", "Indicator Name"],
    value_vars=years,
    var_name="anio",
    value_name="gasto_pib_raw"
)
df_long["anio"] = df_long["anio"].astype(int)
df_long["gasto_pib_raw"] = pd.to_numeric(df_long["gasto_pib_raw"], errors="coerce")
df_long = df_long.sort_values(["Country Code", "anio"]).reset_index(drop=True)

# Conservar economias con al menos 1 observacion valida en 2020-2025
valid_mask = df_long.groupby("Country Code")["gasto_pib_raw"].transform(lambda s: s.notna().any())
df_clean = df_long[valid_mask].copy()

# Imputacion justificada (interpolacion lineal + arrastre intra-pais) y bandera de trazabilidad
df_clean["es_imputado"] = np.where(df_clean["gasto_pib_raw"].isna(), 1, 0)
df_clean["gasto_pib_imputado"] = (
    df_clean.groupby("Country Code")["gasto_pib_raw"]
    .transform(lambda s: s.interpolate(method="linear").ffill().bfill())
)

# Tratamiento de atipicos mediante criterio IQR (winsorizacion)
q1 = df_clean["gasto_pib_imputado"].quantile(0.25)
q3 = df_clean["gasto_pib_imputado"].quantile(0.75)
iqr = q3 - q1
lower_bound = max(0.0, q1 - 1.5 * iqr)
upper_bound = q3 + 1.5 * iqr

df_clean["es_atipico"] = np.where(
    (df_clean["gasto_pib_imputado"] < lower_bound) | (df_clean["gasto_pib_imputado"] > upper_bound),
    1,
    0
)
df_clean["gasto_pib_pct"] = df_clean["gasto_pib_imputado"].clip(lower=lower_bound, upper=upper_bound).round(4)

# Variables derivadas
df_clean["variacion_interanual_pp"] = df_clean.groupby("Country Code")["gasto_pib_pct"].diff().fillna(0.0).round(4)
df_clean["nivel_gasto_publico"] = pd.cut(
    df_clean["gasto_pib_pct"],
    bins=[-np.inf, 20.0, 35.0, np.inf],
    labels=["Bajo (<20%)", "Moderado (20%-35%)", "Alto (>35%)"]
).astype(str)
df_clean["alerta_expansion_fiscal"] = np.where(df_clean["variacion_interanual_pp"] >= 3.0, 1, 0)

# 4. Creacion de base de datos SQLite y carga
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)

conn = sqlite3.connect(DB_PATH)
with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
    conn.executescript(f.read())

regiones = sorted(df_clean["Region"].unique())
conn.executemany("INSERT INTO cat_regiones (nombre_region) VALUES (?)", [(r,) for r in regiones])
region_map = dict(conn.execute("SELECT nombre_region, region_id FROM cat_regiones").fetchall())

economias = df_clean[["Country Code", "Country Name", "Region", "Income_Group"]].drop_duplicates("Country Code").copy()
economias["region_id"] = economias["Region"].map(region_map)
conn.executemany(
    "INSERT INTO cat_economias (country_code, country_name, region_id, income_group) VALUES (?, ?, ?, ?)",
    economias[["Country Code", "Country Name", "region_id", "Income_Group"]].itertuples(index=False, name=None)
)

fact_cols = [
    "Country Code", "anio", "Indicator Code", "gasto_pib_raw",
    "gasto_pib_pct", "variacion_interanual_pp", "nivel_gasto_publico",
    "alerta_expansion_fiscal", "es_imputado", "es_atipico"
]
records = [tuple(None if pd.isna(x) else x for x in row) for row in df_clean[fact_cols].itertuples(index=False, name=None)]
conn.executemany(
    """INSERT INTO fact_gasto_publico (
        country_code, anio, indicator_code, gasto_pib_original,
        gasto_pib_pct, variacion_interanual_pp, nivel_gasto_publico,
        alerta_expansion_fiscal, es_imputado, es_atipico
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
    records
)
conn.commit()

# 5. Consultas de verificacion
print("\nTotal registros en fact_gasto_publico:", conn.execute("SELECT COUNT(*) FROM fact_gasto_publico").fetchone()[0])
df_verif = pd.read_sql_query("""
SELECT r.nombre_region AS region, COUNT(DISTINCT e.country_code) AS economias,
       ROUND(AVG(f.gasto_pib_pct), 2) AS promedio_gasto_pib
FROM fact_gasto_publico f
JOIN cat_economias e ON f.country_code = e.country_code
JOIN cat_regiones r ON e.region_id = r.region_id
GROUP BY r.nombre_region
ORDER BY promedio_gasto_pib DESC
""", conn)
print(df_verif.to_string(index=False))
conn.close()
