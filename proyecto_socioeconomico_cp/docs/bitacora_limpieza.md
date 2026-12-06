# Bitacora de Decisiones de Limpieza y Transformacion

## 1. Exploracion Inicial del Dataset Crudo
- **Archivo origen:** `datos/API_GC.XPN.TOTL.GD.ZS_DS2_es_excel_v2_3482.xls` y `datos/gasto_pib_mundial_raw.csv`.
- **Dimensiones iniciales:** 266 filas por 70 columnas (identificadores mas series anuales 1960–2025).
- **Ventana temporal:** **2020–2025** (6 anos).
- **Diagnostico de nulos en 2020–2025:** `2020` (111), `2021` (123), `2022` (135), `2023` (167), `2024` (264), `2025` (266).
- **Duplicados y fuera de rango:** 0 codigos duplicados y 0 valores negativos o mayores a 150% del PIB.

## 2. Decisiones de Limpieza y Justificacion Tecnica
1. **Filtrado de cobertura:** Se excluyeron 106 economias/agregados sin ningun dato en 2020–2025, conservando **160 economias/regiones** (`960` registros anuales).
2. **Normalizacion Wide -> Long:** Se estructuraron los anos como enteros (`INTEGER`) y los valores como punto flotante (`REAL`), asignando etiquetas limpias a los agregados regionales.
3. **Imputacion trazable:** Interpolacion lineal intra-pais mas arrastre (`ffill`/`bfill`), conservando el valor crudo en `gasto_pib_original` y marcando estimaciones con `es_imputado = 1`.
4. **Tratamiento de atipicos (IQR):** Con `Q1 = 19.40%`, `Q3 = 35.34%` e `IQR = 15.94%`, se aplico winsorizacion en el limite superior `Q3 + 1.5 * IQR = 59.25%` sobre **21 registros extremos** (`es_atipico = 1`).
5. **Variables derivadas:** `variacion_interanual_pp`, `nivel_gasto_publico` y `alerta_expansion_fiscal`.
6. **Persistencia relacional en SQLite:** Esquema normalizado (`cat_regiones`, `cat_economias`, `fact_gasto_publico`) con claves primarias, foraneas e indices en `db/socioeconomico_mundial.sqlite`.
