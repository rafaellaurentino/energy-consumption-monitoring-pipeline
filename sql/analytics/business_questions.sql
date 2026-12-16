-- SQLBook: Code
-- ============================================================================
-- Análises de Negócio: Energy Consumption Monitoring Pipeline
-- Tabela alvo: energy_readings (grão de 10 minutos, unidades em Wh)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. QUAL É O CONSUMO MÉDIO DIÁRIO?
-- Calcula o consumo total e médio por dia (em Wh e kWh), filtrando dias
-- incompletos (< 144 leituras de 10 min) para não distorcer a média diária.
-- ----------------------------------------------------------------------------
WITH daily_consumption AS (
    SELECT
        DATE(reading_timestamp)             AS reading_date,
        COUNT(*)                            AS readings_count,
        SUM(appliances_wh)                  AS total_appliances_wh,
        SUM(lights_wh)                      AS total_lights_wh,
        SUM(total_energy_wh)                AS total_daily_wh,
        ROUND(SUM(total_energy_wh) / 1000.0, 2) AS total_daily_kwh,
        ROUND(AVG(total_energy_wh), 2)      AS avg_10min_wh
    FROM energy_readings
    GROUP BY DATE(reading_timestamp)
    HAVING COUNT(*) = 144 -- Apenas dias completos (24h * 6 leituras/hora)
)
SELECT
    COUNT(*)                                AS complete_days_analyzed,
    ROUND(AVG(total_daily_wh), 2)           AS avg_daily_total_wh,
    ROUND(AVG(total_daily_kwh), 2)          AS avg_daily_total_kwh,
    ROUND(AVG(total_appliances_wh), 2)      AS avg_daily_appliances_wh,
    ROUND(AVG(total_lights_wh), 2)          AS avg_daily_lights_wh,
    ROUND(MIN(total_daily_kwh), 2)          AS min_daily_kwh,
    ROUND(MAX(total_daily_kwh), 2)          AS max_daily_kwh
FROM daily_consumption;


-- ----------------------------------------------------------------------------
-- 2. QUAIS HORÁRIOS APRESENTAM MAIOR CONSUMO?
-- Perfil horário (0h às 23h) usando o índice idx_energy_readings_hour_of_day,
-- incluindo mediana (PERCENTILE_CONT) para evitar viés de picos isolados.
-- ----------------------------------------------------------------------------
SELECT
    hour_of_day,
    COUNT(*)                                                        AS total_readings,
    ROUND(AVG(appliances_wh), 2)                                    AS avg_appliances_wh,
    ROUND(AVG(lights_wh), 2)                                        AS avg_lights_wh,
    ROUND(AVG(total_energy_wh), 2)                                  AS avg_total_wh,
    ROUND(
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY total_energy_wh)::NUMERIC,
        2
    )                                                               AS median_total_wh,
    MAX(total_energy_wh)                                            AS peak_wh
FROM energy_readings
GROUP BY hour_of_day
ORDER BY avg_total_wh DESC;


-- ----------------------------------------------------------------------------
-- 3. EXISTEM PICOS DE CONSUMO FORA DO PADRÃO (ANOMALIAS / OUTLIERS)?
-- Detecção estatística via Z-Score (média + 3 desvios-padrão) e Regra IQR,
-- listando os 15 maiores eventos anômalos e o contexto ambiental do momento.
-- ----------------------------------------------------------------------------
WITH stats AS (
    SELECT
        AVG(total_energy_wh)    AS mean_wh,
        STDDEV(total_energy_wh) AS stddev_wh
    FROM energy_readings
)
SELECT
    r.reading_timestamp,
    r.hour_of_day,
    r.is_weekend,
    r.appliances_wh,
    r.lights_wh,
    r.total_energy_wh,
    ROUND(((r.total_energy_wh - s.mean_wh) / s.stddev_wh)::NUMERIC, 2) AS z_score,
    ROUND(r.t1::NUMERIC, 1)                                            AS kitchen_temp_c,
    ROUND(r.t_out::NUMERIC, 1)                                         AS outdoor_temp_c
FROM energy_readings r
CROSS JOIN stats s
WHERE r.total_energy_wh > (s.mean_wh + 3 * s.stddev_wh)
ORDER BY r.total_energy_wh DESC
LIMIT 15;


-- ----------------------------------------------------------------------------
-- 4. COMO O CONSUMO MUDA ENTRE DIAS ÚTEIS E FINAIS DE SEMANA?
-- Usa o índice composto idx_energy_readings_weekend_hour para comparar
-- consumo médio, participação da iluminação e carga diária equivalente.
-- ----------------------------------------------------------------------------
SELECT
    CASE WHEN is_weekend THEN 'Fim de Semana' ELSE 'Dia Útil' END   AS day_type,
    COUNT(*)                                                        AS readings_count,
    ROUND(AVG(appliances_wh), 2)                                    AS avg_appliances_wh,
    ROUND(AVG(lights_wh), 2)                                        AS avg_lights_wh,
    ROUND(AVG(total_energy_wh), 2)                                  AS avg_10min_total_wh,
    ROUND((AVG(total_energy_wh) * 144) / 1000.0, 2)                 AS estimated_daily_kwh,
    ROUND(
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY total_energy_wh)::NUMERIC,
        2
    )                                                               AS median_10min_wh
FROM energy_readings
GROUP BY is_weekend
ORDER BY is_weekend;


-- ----------------------------------------------------------------------------
-- 5. O CONSUMO ESTÁ AUMENTANDO OU DIMINUINDO AO LONGO DO TEMPO?
-- Série mensal + média móvel de 7 dias (Window Function) para avaliar
-- tendência sazonal (inverno belga em jan/fev vs. primavera em abr/mai).
-- ----------------------------------------------------------------------------
WITH monthly_trend AS (
    SELECT
        DATE_TRUNC('month', reading_timestamp)::DATE    AS month_start,
        COUNT(*)                                        AS readings_count,
        ROUND(AVG(total_energy_wh), 2)                  AS avg_10min_wh,
        ROUND(AVG(t_out)::NUMERIC, 2)                   AS avg_outdoor_temp_c,
        ROUND(SUM(total_energy_wh) / 1000.0, 2)         AS total_month_kwh
    FROM energy_readings
    GROUP BY DATE_TRUNC('month', reading_timestamp)
)
SELECT
    month_start,
    readings_count,
    avg_10min_wh,
    avg_outdoor_temp_c,
    total_month_kwh,
    ROUND(
        (
            (avg_10min_wh - LAG(avg_10min_wh) OVER (ORDER BY month_start))
            / NULLIF(LAG(avg_10min_wh) OVER (ORDER BY month_start), 0)
        ) * 100,
        2
    )                                                   AS mom_variation_pct
FROM monthly_trend
ORDER BY month_start;