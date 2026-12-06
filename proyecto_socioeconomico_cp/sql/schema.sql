-- Esquema Relacional Normalizado - Entregable 1
-- Sistema de Analisis Socioeconomico Mundial (2020-2025)

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_gasto_publico;
DROP TABLE IF EXISTS cat_economias;
DROP TABLE IF EXISTS cat_regiones;

-- 1. Catalogo de Regiones
CREATE TABLE cat_regiones (
    region_id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre_region TEXT NOT NULL UNIQUE
);

-- 2. Catalogo de Economias (Paises y Agregados)
CREATE TABLE cat_economias (
    country_code TEXT PRIMARY KEY,
    country_name TEXT NOT NULL,
    region_id INTEGER NOT NULL,
    income_group TEXT NOT NULL,
    FOREIGN KEY (region_id) REFERENCES cat_regiones(region_id)
);

-- 3. Tabla Principal de Hechos: Serie Historica Limpia (2020-2025)
CREATE TABLE fact_gasto_publico (
    registro_id INTEGER PRIMARY KEY AUTOINCREMENT,
    country_code TEXT NOT NULL,
    anio INTEGER NOT NULL CHECK (anio BETWEEN 2020 AND 2025),
    indicator_code TEXT NOT NULL,
    gasto_pib_original REAL,
    gasto_pib_pct REAL NOT NULL,
    variacion_interanual_pp REAL NOT NULL,
    nivel_gasto_publico TEXT NOT NULL,
    alerta_expansion_fiscal INTEGER NOT NULL CHECK (alerta_expansion_fiscal IN (0, 1)),
    es_imputado INTEGER NOT NULL CHECK (es_imputado IN (0, 1)),
    es_atipico INTEGER NOT NULL CHECK (es_atipico IN (0, 1)),
    UNIQUE (country_code, anio),
    FOREIGN KEY (country_code) REFERENCES cat_economias(country_code)
);

-- Indices para acelerar consultas por region, anio y nivel fiscal
CREATE INDEX idx_economias_region ON cat_economias(region_id);
CREATE INDEX idx_economias_income ON cat_economias(income_group);
CREATE INDEX idx_fact_anio ON fact_gasto_publico(anio);
CREATE INDEX idx_fact_country_anio ON fact_gasto_publico(country_code, anio);
CREATE INDEX idx_fact_nivel ON fact_gasto_publico(nivel_gasto_publico);
