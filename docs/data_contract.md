# 📋 Data Contract & Dicionário de Dados

Este documento formaliza o contrato de dados entre a fonte bruta (UCI Appliances Energy Prediction) e a tabela analítica `energy_readings` no PostgreSQL.

---

## 1. Regras de Qualidade e Severidade

| Regra | Colunas Afetadas | Severidade | Ação do Pipeline |
| :--- | :--- | :--- | :--- |
| **Schema obrigatório** | Todas as 27 colunas esperadas | `ERROR` | Aborta com `ValueError` |
| **Completude crítica** | `reading_timestamp`, `appliances_wh`, `lights_wh` | `ERROR` | Aborta com `ValueError` |
| **Faixa física de consumo** | `appliances_wh` `[1, 5000]`, `lights_wh` `[0, 500]` | `ERROR` | Aborta com `ValueError` |
| **Unicidade temporal** | `reading_timestamp` | `WARNING` | Deduplica (`keep='first'`) |
| **Sanidade de sensores** | Temperaturas internas `[5, 45] °C`, externas `[-25, 45] °C`, umidade `[0, 100] %` | `WARNING` | Converte anomalia para `NaN` |
| **Colunas de ruído** | `rv1`, `rv2` | `INFO` | Descartadas na camada `clean` |

---

## 2. Dicionário de Dados (`energy_readings`)

Grão da tabela: **1 leitura a cada 10 minutos** (horário local sem offset de fuso explícito).

| Coluna | Tipo PostgreSQL | Nulável | Descrição |
| :--- | :--- | :--- | :--- |
| `reading_timestamp` | `TIMESTAMP` (PK) | Não | Data e hora local da medição |
| `appliances_wh` | `NUMERIC(10, 2)` | Não | Consumo de eletrodomésticos na janela de 10 min (Wh) |
| `lights_wh` | `NUMERIC(10, 2)` | Não | Consumo de iluminação na janela de 10 min (Wh) |
| `total_energy_wh` | `NUMERIC(10, 2)` | Não | Feature derivada: `appliances_wh + lights_wh` (Wh) |
| `hour_of_day` | `SMALLINT` | Não | Feature derivada: hora do dia (`0` a `23`) |
| `day_of_week` | `SMALLINT` | Não | Feature derivada: dia da semana (`0` = Segunda a `6` = Domingo) |
| `is_weekend` | `BOOLEAN` | Não | Feature derivada: `TRUE` para sábado/domingo |
| `t1` a `t5`, `t7` a `t9` | `DOUBLE PRECISION` | Sim | Temperaturas internas dos cômodos (°C) |
| `t6`, `t_out` | `DOUBLE PRECISION` | Sim | Temperaturas externas — norte da casa e estação (°C) |
| `rh_1` a `rh_9`, `rh_out` | `DOUBLE PRECISION` | Sim | Umidades relativas internas e externa (%) |
| `press_mm_hg` | `DOUBLE PRECISION` | Sim | Pressão atmosférica (mm Hg) |
| `windspeed` | `DOUBLE PRECISION` | Sim | Velocidade do vento (m/s) |
| `visibility` | `DOUBLE PRECISION` | Sim | Visibilidade meteorológica (km) |
| `tdewpoint` | `DOUBLE PRECISION` | Sim | Temperatura do ponto de orvalho (°C) |
| `loaded_at` | `TIMESTAMPTZ` | Não | Timestamp de auditoria da carga/UPSERT no banco |