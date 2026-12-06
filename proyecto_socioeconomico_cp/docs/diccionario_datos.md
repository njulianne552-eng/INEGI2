# Diccionario de Datos — Proyecto Socioeconomico Mundial (2020–2025)

**Indicador Principal:** Gasto del gobierno central (% del PIB) — `GC.XPN.TOTL.GD.ZS`  
**Fuente Primaria:** Banco Mundial (*World Development Indicators*) / Fondo Monetario Internacional  

| Variable | Tipo de Dato | Descripcion | Valores Posibles / Rango | Notas de Calidad |
| :--- | :--- | :--- | :--- | :--- |
| `registro_id` | `INTEGER` | Clave primaria autoincremental del registro historico en la tabla de hechos. | 1 a 960 | Generada por SQLite; unica por combinacion (country_code, anio). |
| `country_code` | `TEXT` | Codigo estandar ISO 3166-1 alfa-3 de la economia o agregado regional (clave foranea a cat_economias). | 3 caracteres (ej. MEX, USA, WLD) | Sin nulos; 160 economias con cobertura valida en 2020-2025. |
| `country_name` | `TEXT` | Nombre oficial de la economia o agregado regional en espanol. | Texto no vacio (ej. Mexico, Brasil, Mundo) | Se imputaron codigos en agregados regionales donde el nombre venia nulo. |
| `region_id` | `INTEGER` | Identificador numerico de la region geografica (clave foranea a cat_regiones). | 1 a 7 | Normalizado en tabla catalogo cat_regiones. |
| `nombre_region` | `TEXT` | Nombre de la region geografica del Banco Mundial o categoria de agregados. | 7 categorias institucionales | Los registros agregados sin region geografica se clasificaron como 'Agregados regionales / globales'. |
| `income_group` | `TEXT` | Clasificacion de nivel de ingreso segun el Banco Mundial. | Ingreso alto, Ingreso mediano alto, Ingreso mediano bajo, Ingreso bajo, Agregados | Sin nulos tras normalizacion. |
| `anio` | `INTEGER` | Ano calendario de la observacion dentro del horizonte de estudio pandemia-pospandemia. | 2020 a 2025 | Restriccion CHECK (anio BETWEEN 2020 AND 2025). |
| `indicator_code` | `TEXT` | Codigo tecnico oficial del indicador en World Development Indicators. | GC.XPN.TOTL.GD.ZS | Constante para todo el dataset. |
| `gasto_pib_original` | `REAL` | Valor original reportado del gasto del gobierno central como porcentaje del PIB antes de imputacion y acotamiento. | 3.77 a 126.94 o NULL | Conserva la trazabilidad exacta del dato crudo; contiene NULL en anos sin reporte. |
| `gasto_pib_pct` | `REAL` | Valor limpio y analitico del gasto del gobierno central (% del PIB) tras imputacion y tratamiento de atipicos. | 3.77 a 59.25 | Sin nulos; valores extremos superiores acotados por criterio IQR (Q3 + 1.5 * IQR = 59.25%). |
| `variacion_interanual_pp` | `REAL` | Variable derivada 1: cambio absoluto en puntos porcentuales del gasto/PIB respecto al ano inmediato anterior del mismo pais. | -35.00 a +35.00 (0.00 en 2020) | Permite medir contraccion o expansion fiscal ano contra ano. |
| `nivel_gasto_publico` | `TEXT` | Variable derivada 2: clasificacion categorica del tamano del gasto publico respecto al PIB. | Bajo (<20%), Moderado (20%-35%), Alto (>35%) | Facilita segmentacion y analisis comparativo entre economias. |
| `alerta_expansion_fiscal` | `INTEGER` | Variable derivada 3: indicador binario que senala si el pais registro una expansion fiscal interanual >= 3.0 puntos porcentuales. | 0 (No) o 1 (Si) | Util para detectar choques de gasto extraordinario durante 2020-2023. |
| `es_imputado` | `INTEGER` | Bandera de calidad de datos que indica si el valor fue estimado mediante interpolacion/arrastre (1) o proviene de reporte oficial (0). | 0 (Oficial) o 1 (Imputado) | Garantiza transparencia metodologica especialmente en 2024 y 2025. |
| `es_atipico` | `INTEGER` | Bandera de calidad que identifica registros cuyo valor original superaba el limite superior IQR (59.25% del PIB). | 0 (Normal) o 1 (Atipico acotado) | 21 registros atipicos detectados y acotados sin eliminar el pais. |