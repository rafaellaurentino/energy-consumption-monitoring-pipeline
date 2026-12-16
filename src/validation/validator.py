import pandas as pd

from src.logger import get_logger

logger = get_logger(__name__)

# Colunas esperadas no CSV bruto (Gate de Entrada)
RAW_REQUIRED_COLUMNS: list[str] = [
    "date",
    "Appliances",
    "lights",
    "T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9",
    "RH_1", "RH_2", "RH_3", "RH_4", "RH_5", "RH_6", "RH_7", "RH_8", "RH_9",
    "T_out",
    "Press_mm_hg",
    "RH_out",
    "Windspeed",
    "Visibility",
    "Tdewpoint",
]

# Colunas obrigatórias após transformação (alinhadas 1:1 com sql/schema.sql)
PROCESSED_REQUIRED_COLUMNS: list[str] = [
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

CRITICAL_NON_NULL_COLUMNS: list[str] = [
    "reading_timestamp",
    "appliances_wh",
    "lights_wh",
    "total_energy_wh",
    "hour_of_day",
    "day_of_week",
    "is_weekend",
]

CONSUMPTION_RANGES: dict[str, tuple[float, float]] = {
    "appliances_wh": (1.0, 5000.0),
    "lights_wh": (0.0, 500.0),
    "total_energy_wh": (1.0, 5500.0),
}


def validate_raw_schema(df: pd.DataFrame) -> None:
    """Gate de Entrada: valida schema bruto antes da limpeza."""
    logger.info("Executando Gate de Entrada (validação de schema bruto)...")

    if df.empty:
        msg = "DataFrame bruto está vazio (0 registros)."
        logger.error(msg)
        raise ValueError(msg)

    missing_cols = set(RAW_REQUIRED_COLUMNS) - set(df.columns)
    if missing_cols:
        msg = f"Colunas obrigatórias ausentes no arquivo bruto: {sorted(missing_cols)}"
        logger.error(msg)
        raise ValueError(msg)

    logger.info("Gate de Entrada aprovado com sucesso.")


def validate_processed_data(df: pd.DataFrame) -> None:
    """Gate de Saída: garante contrato final antes do Parquet e PostgreSQL."""
    logger.info(f"Executando Gate de Saída ({len(df)} registros)...")

    missing_cols = set(PROCESSED_REQUIRED_COLUMNS) - set(df.columns)
    if missing_cols:
        msg = f"Colunas ausentes após transformação: {sorted(missing_cols)}"
        logger.error(msg)
        raise ValueError(msg)

    if not pd.api.types.is_datetime64_any_dtype(df["reading_timestamp"]):
        msg = "Coluna 'reading_timestamp' não está no formato datetime64."
        logger.error(msg)
        raise ValueError(msg)

    if df["reading_timestamp"].duplicated().any():
        msg = "Existem timestamps duplicados após a etapa de transformação."
        logger.error(msg)
        raise ValueError(msg)

    for col in CRITICAL_NON_NULL_COLUMNS:
        null_count = int(df[col].isna().sum())
        if null_count > 0:
            msg = f"Coluna crítica '{col}' contém {null_count} valores nulos."
            logger.error(msg)
            raise ValueError(msg)

    for col, (min_val, max_val) in CONSUMPTION_RANGES.items():
        invalid = df[(df[col] < min_val) | (df[col] > max_val)]
        if not invalid.empty:
            msg = (
                f"Violação crítica em '{col}': {len(invalid)} registros "
                f"fora da faixa [{min_val}, {max_val}] Wh."
            )
            logger.error(msg)
            raise ValueError(msg)

    logger.info("Gate de Saída aprovado: dados prontos para persistência.")