# Proyecto Socioeconomico Mundial (2020–2025) — Proyecto Completo

Este repositorio integra tanto el **Entregable 1 (Pipeline de Limpieza, Jupyter Notebook, Diccionario de Datos, Esquema SQL y Base de Datos SQLite)** como la **Aplicacion Web Interactiva en Flask** conectada directamente a la base de datos SQLite limpia.

## Estructura del Proyecto
- `datos/`
  - `API_GC.XPN.TOTL.GD.ZS_DS2_es_excel_v2_3482.xls`: Dataset oficial del Banco Mundial.
  - `gasto_pib_mundial_raw.csv`: Exportacion CSV cruda para exploracion inicial.
- `notebooks/`
  - `01_limpieza_y_bd.ipynb`: Jupyter Notebook paso a paso con exploracion inicial, limpieza, imputacion, tratamiento de atipicos (IQR), variables derivadas, carga a SQLite y consultas de verificacion.
  - `pipeline_limpieza_y_bd.py`: Script reproducible equivalente para regenerar la base de datos desde consola.
- `sql/schema.sql`: Esquema relacional normalizado (`cat_regiones`, `cat_economias`, `fact_gasto_publico`) e indices.
- `db/socioeconomico_mundial.sqlite`: Base de datos SQLite limpia y lista para consultar.
- `docs/`
  - `diccionario_datos.md` y `diccionario_datos.csv`: Diccionario de variables y notas de calidad.
  - `bitacora_limpieza.md`: Bitacora metodologica de limpieza y transformacion.
- `app.py` y `templates/index.html`: Aplicacion web interactiva en Flask que consulta `db/socioeconomico_mundial.sqlite`.
- `requirements.txt`: Dependencias compatibles con Python 3.11–3.14.

## Guia Rapida de Ejecucion
1. Instalar dependencias:
   ```bash
   pip install --prefer-binary -r requirements.txt
   ```
2. Ejecutar el Jupyter Notebook (`notebooks/01_limpieza_y_bd.ipynb`) en VS Code o iniciando Jupyter:
   ```bash
   jupyter notebook
   ```
   *(Opcional desde consola: `python notebooks/pipeline_limpieza_y_bd.py`)*
3. Iniciar la aplicacion web en Flask:
   ```bash
   python app.py
   ```
   Abrir en el navegador: `http://127.0.0.1:5000/?start=2020&end=2023&view=bar`
