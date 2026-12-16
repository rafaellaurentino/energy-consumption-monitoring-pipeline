# ⚡ Energy Consumption Monitoring Pipeline

Pipeline ETL end-to-end para ingestão, validação de contrato de dados, saneamento de sensores IoT, armazenamento colunar em Parquet e carga idempotente em PostgreSQL 16 (via Docker) para análise de consumo energético residencial.

---

## 🎯 Problema de Negócio

Monitorar o consumo elétrico de uma residência equipada com sensores IoT (leituras a cada 10 minutos) e responder a cinco perguntas operacionais:

1. **Qual é o consumo médio diário?**
2. **Quais horários apresentam maior consumo?**
3. **Existem picos de consumo fora do padrão (anomalias)?**
4. **Como o consumo muda entre dias úteis e finais de semana?**
5. **O consumo está aumentando ou diminuindo ao longo do tempo?**

---

## 🏗️ Arquitetura do Pipeline

```text
[UCI ML Repository CSV]
         │
         ▼  (1. Extract - Idempotente + Timeout + Logs)
  data/raw/energydata_complete.csv (11.42 MB)
         │
         ▼  (2. Data Quality Gate 1 - Schema Bruto)
  src/validation/validator.py
         │
         ▼  (3. Transform & Feature Engineering)
  src/transformation/clean.py  ──► data/processed/energy_cleaned.parquet (1.07 MB)
         │
         ▼  (4. Data Quality Gate 2 - Contrato de Saída)
  src/validation/validator.py
         │
         ▼  (5. Load - Batch UPSERT ON CONFLICT)
  PostgreSQL 16 (Docker Compose) ──► sql/analytics/business_questions.sql
```

### Decisões Técnicas e Engenharia de Dados

* **Idempotência de Ponta a Ponta:**
  * **Ingestão (`src/ingestion/extract.py`):** Verifica a existência do arquivo na camada `raw` antes de requisitar novamente à fonte externa.
  * **Carga (`src/database/load.py`):** Utiliza `psycopg2.extras.execute_values` com `INSERT ... ON CONFLICT (reading_timestamp) DO UPDATE`, permitindo reprocessar lotes sem violação de chave primária (`UniqueViolation`) ou duplicação de registros.
* **Data Quality em Dois Gates (`src/validation/validator.py`):**
  * **Falhas Críticas (`ERROR` + `ValueError`):** Colunas obrigatórias ausentes, timestamps inválidos, nulos ou valores fisicamente impossíveis nas métricas de energia (`appliances_wh`, `lights_wh`) abortam o pipeline antes de tocar no banco.
  * **Falhas Não Críticas (`WARNING` + Saneamento):** Timestamps duplicados são deduplicados (`keep='first'`) e leituras fora de faixa física em sensores ambientais (temperaturas e umidades) são convertidas para `NaN` sem descartar o registro de consumo energético do intervalo.
* **Camada Processed em Apache Parquet (`pyarrow`):** Reduz o armazenamento de `11.42 MB` (CSV) para `1.07 MB` (~90% de compressão), preservando tipagem estrita (`datetime64`, `float64`, `int32`, `bool`).
* **Modelagem DDL Defensiva (`sql/schema.sql`):** Uso de `TIMESTAMP` sem fuso horário para preservar a hora local das medições, `NUMERIC(10, 2)` para métricas de energia, `DOUBLE PRECISION` para telemetria contínua, `CHECK` constraints físicas e índices B-Tree compostos para consultas horárias e de fim de semana.

---

## 📂 Estrutura do Projeto

```text
energy_consumption_monitoring_pipeline/
├── data/
│   ├── raw/                  # Dados brutos imutáveis (CSV)
│   └── processed/            # Dados limpos e tipados (Parquet)
├── docs/
│   └── data_contract.md      # Contrato de dados e dicionário de colunas
├── logs/
│   └── pipeline.log          # Logs estruturados de execução
├── sql/
│   ├── schema.sql            # DDL PostgreSQL (tabela, constraints e índices)
│   └── analytics/
│       └── business_questions.sql  # Queries analíticas de negócio
├── src/
│   ├── database/
│   │   └── load.py           # Conexão via .env e UPSERT em lotes
│   ├── ingestion/
│   │   └── extract.py        # Download idempotente da fonte UCI
│   ├── transformation/
│   │   └── clean.py          # Padronização snake_case, saneamento e features
│   ├── validation/
│   │   └── validator.py      # Gates de entrada e saída (Data Contract)
│   ├── logger.py             # Configuração centralizada de logging
│   └── pipeline.py           # Orquestrador ETL principal
├── tests/
│   └── test_validator.py     # Testes unitários com pytest
├── .env.example              # Template de variáveis de ambiente
├── docker-compose.yml        # Container PostgreSQL 16 + init automático
└── requirements.txt          # Dependências do projeto
```

---

## 🚀 Como Executar Localmente

### 1. Pré-requisitos
* Python 3.11+
* Docker e Docker Compose

### 2. Clonar e configurar o ambiente
```bash
git clone [https://github.com/rafaellaurentino/energy-consumption-monitoring-pipeline.git](https://github.com/rafaellaurentino/energy-consumption-monitoring-pipeline.git)
cd energy-consumption-monitoring-pipeline

python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configurar variáveis de ambiente e subir o PostgreSQL
```bash
cp .env.example .env
docker compose up -d
```

### 4. Executar o Pipeline ETL Completo
```bash
python -m src.pipeline
```

### 5. Executar os Testes Unitários e as Análises SQL
```bash
# Testes automatizados de Data Quality
pytest -v

# Executar consultas analíticas no PostgreSQL (PowerShell)
Get-Content sql/analytics/business_questions.sql | docker exec -i energy_monitoring_db psql -U energy_user -d energy_monitoring
```

---

## 📊 Principais Insights Encontrados

| Métrica / Dimensão | Resultado Observado |
| :--- | :--- |
| **Consumo Médio Diário** | **14,57 kWh/dia** (`14.566,99 Wh` em 136 dias completos), variando de `5,40 kWh` a `27,69 kWh`. |
| **Composição da Carga** | **96,3%** eletrodomésticos (`14,03 kWh/dia`) vs. **3,7%** iluminação (`0,54 kWh/dia`). |
| **Horário de Pico** | Entre **17h e 19h**, com ápice às **18h** (`197,76 Wh`/10 min — 4x acima da base da madrugada de `~49 Wh`). |
| **Anomalias (> 3σ)** | Picos de até **1.110 Wh** em 10 min (*Z-Score* `9,66`), concentrados no início da noite em dias frios de janeiro. |
| **Úteis vs. Fim de Semana** | Finais de semana consomem mais (**14,94 kWh/dia**, mediana `70 Wh`) que dias úteis (**14,49 kWh/dia**, mediana `60 Wh`). |
| **Tendência Sazonal** | Redução de consumo do inverno para a primavera: de **`107,29 Wh`/10 min** em fevereiro (`4,82 °C` externos) para **`95,97 Wh`/10 min** em maio (`13,76 °C`). |

---

## 🛠️ Stack Tecnológica

* **Linguagem:** Python 3 (Pandas, PyArrow, Requests, Psycopg2, Python-Dotenv)
* **Banco de Dados:** PostgreSQL 16
* **Infraestrutura:** Docker & Docker Compose
* **Qualidade e Testes:** Pytest & Logging estruturado