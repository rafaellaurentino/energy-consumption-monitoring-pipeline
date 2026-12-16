-- SQLBook: Code
-- ============================================================================
-- Schema: Energy Consumption Monitoring Pipeline
-- Target DB: PostgreSQL 16+
-- Descrição: Tabela fato de série temporal (grão de 10 minutos) com
--            constraints de integridade física e índices analíticos.
-- ============================================================================

CREATE TABLE IF NOT EXISTS energy_readings (
    -- Chave Primária Temporal (horário local sem fuso explícito)
    reading_timestamp TIMESTAMP PRIMARY KEY,

    -- Métricas Principais de Consumo (Wh)
    appliances_wh   NUMERIC(10, 2) NOT NULL,
    lights_wh       NUMERIC(10, 2) NOT NULL,
    total_energy_wh NUMERIC(10, 2) NOT NULL,

    -- Features Temporais Pré-computadas
    hour_of_day     SMALLINT NOT NULL,
    day_of_week     SMALLINT NOT NULL,
    is_weekend      BOOLEAN  NOT NULL,

    -- Temperaturas Internas dos Cômodos (°C) - Nullable em caso de falha de sensor
    t1 DOUBLE PRECISION, -- Cozinha
    t2 DOUBLE PRECISION, -- Sala de estar
    t3 DOUBLE PRECISION, -- Lavanderia
    t4 DOUBLE PRECISION, -- Escritório
    t5 DOUBLE PRECISION, -- Banheiro
    t7 DOUBLE PRECISION, -- Sala de passar roupa
    t8 DOUBLE PRECISION, -- Quarto adolescente
    t9 DOUBLE PRECISION, -- Quarto dos pais

    -- Temperaturas Externas (°C)
    t6    DOUBLE PRECISION, -- Lado norte externo da casa
    t_out DOUBLE PRECISION, -- Estação meteorológica

    -- Umidades Relativas (%)
    rh_1   DOUBLE PRECISION,
    rh_2   DOUBLE PRECISION,
    rh_3   DOUBLE PRECISION,
    rh_4   DOUBLE PRECISION,
    rh_5   DOUBLE PRECISION,
    rh_6   DOUBLE PRECISION,
    rh_7   DOUBLE PRECISION,
    rh_8   DOUBLE PRECISION,
    rh_9   DOUBLE PRECISION,
    rh_out DOUBLE PRECISION,

    -- Variáveis Meteorológicas Complementares
    press_mm_hg DOUBLE PRECISION,
    windspeed   DOUBLE PRECISION,
    visibility  DOUBLE PRECISION,
    tdewpoint   DOUBLE PRECISION,

    -- Metadado de Auditoria de Carga
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- ========================================================================
    -- CONSTRAINTS DE INTEGRIDADE E DOMÍNIO FÍSICO
    -- ========================================================================
    CONSTRAINT chk_appliances_wh_range
        CHECK (appliances_wh >= 1 AND appliances_wh <= 5000),

    CONSTRAINT chk_lights_wh_range
        CHECK (lights_wh >= 0 AND lights_wh <= 500),

    CONSTRAINT chk_total_energy_consistency
        CHECK (total_energy_wh = appliances_wh + lights_wh),

    CONSTRAINT chk_hour_of_day_range
        CHECK (hour_of_day BETWEEN 0 AND 23),

    CONSTRAINT chk_day_of_week_range
        CHECK (day_of_week BETWEEN 0 AND 6),

    CONSTRAINT chk_indoor_temp_range
        CHECK (
            (t1 IS NULL OR t1 BETWEEN 5.0 AND 45.0) AND
            (t2 IS NULL OR t2 BETWEEN 5.0 AND 45.0) AND
            (t3 IS NULL OR t3 BETWEEN 5.0 AND 45.0) AND
            (t4 IS NULL OR t4 BETWEEN 5.0 AND 45.0) AND
            (t5 IS NULL OR t5 BETWEEN 5.0 AND 45.0) AND
            (t7 IS NULL OR t7 BETWEEN 5.0 AND 45.0) AND
            (t8 IS NULL OR t8 BETWEEN 5.0 AND 45.0) AND
            (t9 IS NULL OR t9 BETWEEN 5.0 AND 45.0)
        ),

    CONSTRAINT chk_outdoor_temp_range
        CHECK (
            (t6 IS NULL OR t6 BETWEEN -25.0 AND 45.0) AND
            (t_out IS NULL OR t_out BETWEEN -25.0 AND 45.0)
        ),

    CONSTRAINT chk_humidity_range
        CHECK (
            (rh_1 IS NULL OR rh_1 BETWEEN 0.0 AND 100.0) AND
            (rh_2 IS NULL OR rh_2 BETWEEN 0.0 AND 100.0) AND
            (rh_3 IS NULL OR rh_3 BETWEEN 0.0 AND 100.0) AND
            (rh_4 IS NULL OR rh_4 BETWEEN 0.0 AND 100.0) AND
            (rh_5 IS NULL OR rh_5 BETWEEN 0.0 AND 100.0) AND
            (rh_6 IS NULL OR rh_6 BETWEEN 0.0 AND 100.0) AND
            (rh_7 IS NULL OR rh_7 BETWEEN 0.0 AND 100.0) AND
            (rh_8 IS NULL OR rh_8 BETWEEN 0.0 AND 100.0) AND
            (rh_9 IS NULL OR rh_9 BETWEEN 0.0 AND 100.0) AND
            (rh_out IS NULL OR rh_out BETWEEN 0.0 AND 100.0)
        )
);

-- ============================================================================
-- ÍNDICES ANALÍTICOS
-- ============================================================================

-- Otimiza consultas de perfil de consumo por hora do dia
CREATE INDEX IF NOT EXISTS idx_energy_readings_hour_of_day
    ON energy_readings (hour_of_day);

-- Otimiza comparações horárias entre dias úteis e finais de semana
CREATE INDEX IF NOT EXISTS idx_energy_readings_weekend_hour
    ON energy_readings (is_weekend, hour_of_day);

-- Otimiza detecção de picos extremos (TOP N / outliers)
CREATE INDEX IF NOT EXISTS idx_energy_readings_total_energy_desc
    ON energy_readings (total_energy_wh DESC);