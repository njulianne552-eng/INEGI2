import os
import sqlite3
import subprocess
import pandas as pd
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "db", "socioeconomico_mundial.sqlite")
PIPELINE_PATH = os.path.join(BASE_DIR, "notebooks", "pipeline_limpieza_y_bd.py")


def ensure_database():
    if not os.path.exists(DB_PATH):
        subprocess.run(["python", PIPELINE_PATH], check=True)


def get_connection():
    ensure_database()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/")
def index():
    start_year = request.args.get("start", default=2020, type=int)
    end_year = request.args.get("end", default=2025, type=int)
    view_mode = request.args.get("view", default="bar", type=str)
    selected_region = request.args.get("region", default="TODAS", type=str)

    if start_year > end_year:
        start_year, end_year = end_year, start_year

    conn = get_connection()

    regiones = [
        r["nombre_region"]
        for r in conn.execute("SELECT nombre_region FROM cat_regiones ORDER BY nombre_region").fetchall()
    ]

    where_clauses = ["f.anio BETWEEN ? AND ?"]
    params = [start_year, end_year]
    if selected_region != "TODAS":
        where_clauses.append("r.nombre_region = ?")
        params.append(selected_region)
    where_sql = " AND ".join(where_clauses)

    # Agregado por region
    df_region = pd.read_sql_query(
        f"""
        SELECT r.nombre_region AS region,
               COUNT(DISTINCT e.country_code) AS economias,
               ROUND(AVG(f.gasto_pib_pct), 2) AS promedio_gasto_pib,
               ROUND(MIN(f.gasto_pib_pct), 2) AS minimo_gasto_pib,
               ROUND(MAX(f.gasto_pib_pct), 2) AS maximo_gasto_pib
        FROM fact_gasto_publico f
        JOIN cat_economias e ON f.country_code = e.country_code
        JOIN cat_regiones r ON e.region_id = r.region_id
        WHERE {where_sql}
        GROUP BY r.nombre_region
        ORDER BY promedio_gasto_pib DESC
        """,
        conn,
        params=params,
    )

    # Serie anual
    df_anual = pd.read_sql_query(
        f"""
        SELECT f.anio,
               ROUND(AVG(f.gasto_pib_pct), 2) AS promedio_gasto_pib,
               SUM(CASE WHEN f.es_imputado = 0 THEN 1 ELSE 0 END) AS datos_oficiales,
               SUM(f.es_imputado) AS datos_imputados,
               SUM(f.alerta_expansion_fiscal) AS alertas_expansion
        FROM fact_gasto_publico f
        JOIN cat_economias e ON f.country_code = e.country_code
        JOIN cat_regiones r ON e.region_id = r.region_id
        WHERE {where_sql}
        GROUP BY f.anio
        ORDER BY f.anio
        """,
        conn,
        params=params,
    )

    # Top 15 economias por gasto promedio en el rango
    df_top = pd.read_sql_query(
        f"""
        SELECT e.country_code,
               e.country_name,
               r.nombre_region AS region,
               e.income_group,
               ROUND(AVG(f.gasto_pib_pct), 2) AS promedio_gasto_pib,
               ROUND(AVG(f.variacion_interanual_pp), 2) AS variacion_promedio_pp,
               MAX(f.nivel_gasto_publico) AS nivel_gasto_publico
        FROM fact_gasto_publico f
        JOIN cat_economias e ON f.country_code = e.country_code
        JOIN cat_regiones r ON e.region_id = r.region_id
        WHERE {where_sql}
        GROUP BY e.country_code, e.country_name, r.nombre_region, e.income_group
        ORDER BY promedio_gasto_pib DESC
        LIMIT 15
        """,
        conn,
        params=params,
    )

    # KPIs generales
    kpi_row = conn.execute(
        f"""
        SELECT COUNT(*) AS total_registros,
               COUNT(DISTINCT f.country_code) AS total_economias,
               ROUND(AVG(f.gasto_pib_pct), 2) AS promedio_global,
               SUM(f.es_atipico) AS total_atipicos,
               SUM(f.alerta_expansion_fiscal) AS total_alertas
        FROM fact_gasto_publico f
        JOIN cat_economias e ON f.country_code = e.country_code
        JOIN cat_regiones r ON e.region_id = r.region_id
        WHERE {where_sql}
        """,
        params,
    ).fetchone()

    conn.close()

    return render_template(
        "index.html",
        start_year=start_year,
        end_year=end_year,
        view_mode=view_mode,
        selected_region=selected_region,
        regiones=regiones,
        kpis=dict(kpi_row),
        region_labels=df_region["region"].tolist(),
        region_values=df_region["promedio_gasto_pib"].tolist(),
        anual_labels=df_anual["anio"].tolist(),
        anual_values=df_anual["promedio_gasto_pib"].tolist(),
        anual_alertas=df_anual["alertas_expansion"].tolist(),
        top_rows=df_top.to_dict(orient="records"),
    )


@app.route("/api/datos")
def api_datos():
    start_year = request.args.get("start", default=2020, type=int)
    end_year = request.args.get("end", default=2025, type=int)
    conn = get_connection()
    df = pd.read_sql_query(
        """
        SELECT f.country_code, e.country_name, r.nombre_region AS region,
               e.income_group, f.anio, f.gasto_pib_pct,
               f.variacion_interanual_pp, f.nivel_gasto_publico,
               f.alerta_expansion_fiscal, f.es_imputado, f.es_atipico
        FROM fact_gasto_publico f
        JOIN cat_economias e ON f.country_code = e.country_code
        JOIN cat_regiones r ON e.region_id = r.region_id
        WHERE f.anio BETWEEN ? AND ?
        ORDER BY f.country_code, f.anio
        """,
        conn,
        params=[start_year, end_year],
    )
    conn.close()
    return jsonify(df.to_dict(orient="records"))


if __name__ == "__main__":
    ensure_database()
    app.run(debug=True, port=5000)
