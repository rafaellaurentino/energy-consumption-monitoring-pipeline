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