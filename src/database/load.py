import os
from typing import Any

import pandas as pd
import psycopg2
from dotenv import load_dotenv
from psycopg2.extensions import connection as PgConnection
from psycopg2.extras import execute_values

from src.logger import get_logger

logger = get_logger(__name__)

# Colunas da tabela energy_readings (exceto loaded_at, que usa DEFAULT NOW())
TARGET_COLUMNS: list[str] = [
    "reading_timestamp",
    "appliances_wh",
    "lights_wh",
    "total_energy_wh",
    "hour_of_day",
    "day_of_week",
    "is_weekend",
    "t1", "t2", "t3", "t4", "t5", "t6", "t7", "t8", "t9",
    "rh_1", "rh_2", "rh_3", "rh_4", "rh_5", "rh_6", "rh_7", "rh_8", "rh_9",
    "t_out",
    "press_mm_hg",
    "rh_out",
    "windspeed",
    "visibility",
    "tdewpoint",
]


def get_db_connection() -> PgConnection:
    """
    Cria e retorna uma conexão psycopg2 lendo credenciais via variáveis de ambiente.
    """
    load_dotenv(override=True)

    required_vars = ["DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD"]
    missing = [var for var in required_vars if not os.getenv(var)]
    if missing:
        msg = f"Variáveis de ambiente de banco ausentes: {missing}"
        logger.error(msg)
        raise EnvironmentError(msg)

    try:
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST"),
            port=int(os.getenv("DB_PORT", "5432")),
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            options="-c client_encoding=UTF8",
        )
        return conn
    except UnicodeDecodeError as exc:
        msg = (
            "Erro de conexão com o PostgreSQL (mensagem do sistema em Windows-1252). "
            "Verifique se o container Docker está ativo ('docker ps'), se as credenciais "
            "no '.env' batem com o container e se não há outro PostgreSQL local ocupando a porta."
        )
        logger.error(msg)
        raise ConnectionError(msg) from exc
    except psycopg2.Error as exc:
        logger.error(f"Falha ao conectar no PostgreSQL: {exc}")
        raise


def _prepare_records(df: pd.DataFrame) -> list[tuple[Any, ...]]:
    """
    Converte o DataFrame em lista de tuplas Python puras,
    substituindo NaN/NaT por None (NULL no PostgreSQL).
    """
    df_ordered = df[TARGET_COLUMNS].copy()
    # Converte NaN para None de forma segura
    df_clean = df_ordered.astype(object).where(pd.notnull(df_ordered), None)
    return list(df_clean.itertuples(index=False, name=None))


def load_to_postgres(df: pd.DataFrame, batch_size: int = 2000) -> int:
    """
    Realiza carga idempotente (UPSERT) na tabela energy_readings.
    Em caso de conflito na PRIMARY KEY (reading_timestamp), atualiza os valores.
    """
    if df.empty:
        logger.warning(
            "DataFrame vazio recebido para carga. Nenhuma linha inserida.")
        return 0

    missing_cols = set(TARGET_COLUMNS) - set(df.columns)
    if missing_cols:
        msg = f"Colunas ausentes para carga no PostgreSQL: {sorted(missing_cols)}"
        logger.error(msg)
        raise ValueError(msg)

    records = _prepare_records(df)

    cols_sql = ", ".join(TARGET_COLUMNS)
    update_cols = [col for col in TARGET_COLUMNS if col != "reading_timestamp"]
    update_assignments = ",\n            ".join(
        [f"{col} = EXCLUDED.{col}" for col in update_cols] + ["loaded_at = NOW()"]
    )

    upsert_query = f"""
        INSERT INTO energy_readings ({cols_sql})
        VALUES %s
        ON CONFLICT (reading_timestamp)
        DO UPDATE SET
            {update_assignments};
    """

    logger.info(
        f"Iniciando UPSERT de {len(records)} registros em 'energy_readings'...")

    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor() as cursor:
                execute_values(
                    cursor,
                    upsert_query,
                    records,
                    page_size=batch_size,
                )
        logger.info(
            f"UPSERT concluído com sucesso: {len(records)} registros processados."
        )
        return len(records)
    except psycopg2.Error as exc:
        logger.error(
            f"Erro durante o UPSERT no PostgreSQL (rollback executado): {exc}")
        raise
    finally:
        conn.close()
