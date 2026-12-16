from pathlib import Path

import numpy as np
import pandas as pd

from src.logger import get_logger
from src.validation.validator import (
    PROCESSED_REQUIRED_COLUMNS,
    validate_processed_data,
    validate_raw_schema,
)

logger = get_logger(__name__)

COLUMN_RENAME_MAP: dict[str, str] = {
    "date": "reading_timestamp",
    "Appliances": "appliances_wh",
    "lights": "lights_wh",
}

INDOOR_TEMP_COLS: list[str] = ["t1", "t2", "t3", "t4", "t5", "t7", "t8", "t9"]
OUTDOOR_TEMP_COLS: list[str] = ["t6", "t_out"]
HUMIDITY_COLS: list[str] = [
    "rh_1", "rh_2", "rh_3", "rh_4", "rh_5", "rh_6", "rh_7", "rh_8", "rh_9", "rh_out"
]

SENSOR_LIMITS: dict[str, tuple[float, float]] = {
    **{col: (5.0, 45.0) for col in INDOOR_TEMP_COLS},
    **{col: (-25.0, 45.0) for col in OUTDOOR_TEMP_COLS},
    **{col: (0.0, 100.0) for col in HUMIDITY_COLS},
}


def transform_energy_data(
    raw_df: pd.DataFrame,
    output_path: Path = Path("data/processed/energy_cleaned.parquet"),
) -> pd.DataFrame:
    """
    Limpa, padroniza (snake_case + reading_timestamp), saneia sensores,
    cria features de negócio e salva em Parquet.
    """
    validate_raw_schema(raw_df)
    logger.info("Iniciando transformação dos dados...")

    df = raw_df.copy()

    # 1. Remoção de ruído
    noise_cols = [col for col in ["rv1", "rv2"] if col in df.columns]
    if noise_cols:
        df = df.drop(columns=noise_cols)
        logger.info(f"Colunas de ruído descartadas: {noise_cols}")

    # 2. Padronização de nomes (reading_timestamp + snake_case)
    df = df.rename(columns=COLUMN_RENAME_MAP)
    df.columns = [col.lower() for col in df.columns]

    # 3. Tipagem, ordenação cronológica e deduplicação
    df["reading_timestamp"] = pd.to_datetime(df["reading_timestamp"], errors="coerce")
    invalid_dates = int(df["reading_timestamp"].isna().sum())
    if invalid_dates > 0:
        msg = f"Encontrados {invalid_dates} timestamps inválidos em 'reading_timestamp'."
        logger.error(msg)
        raise ValueError(msg)

    df = df.sort_values("reading_timestamp").reset_index(drop=True)

    duplicates_count = int(df["reading_timestamp"].duplicated().sum())
    if duplicates_count > 0:
        logger.warning(
            f"Removidos {duplicates_count} timestamps duplicados (mantendo keep='first')."
        )
        df = df.drop_duplicates(subset=["reading_timestamp"], keep="first").reset_index(drop=True)

    # 4. Conversão numérica respeitando a severidade do contrato
    critical_consumption_cols = ["appliances_wh", "lights_wh"]
    sensor_cols = [
        col for col in df.columns if col not in ["reading_timestamp", *critical_consumption_cols]
    ]

    for col in critical_consumption_cols:
        try:
            df[col] = pd.to_numeric(df[col], errors="raise")
        except (ValueError, TypeError) as exc:
            msg = f"Coluna crítica '{col}' contém valores não numéricos inválidos."
            logger.error(msg)
            raise ValueError(msg) from exc

    for col in sensor_cols:
        nulls_before = int(df[col].isna().sum())
        df[col] = pd.to_numeric(df[col], errors="coerce")
        coerced_count = int(df[col].isna().sum()) - nulls_before
        if coerced_count > 0:
            logger.warning(
                f"Sensor '{col}': {coerced_count} valores não numéricos convertidos para NaN."
            )

    # 5. Saneamento físico de sensores ambientais
    for col, (min_val, max_val) in SENSOR_LIMITS.items():
        out_of_range_mask = (df[col] < min_val) | (df[col] > max_val)
        invalid_count = int(out_of_range_mask.sum())
        if invalid_count > 0:
            logger.warning(
                f"Sensor '{col}': {invalid_count} valores fora da faixa "
                f"[{min_val}, {max_val}] substituídos por NaN."
            )
            df.loc[out_of_range_mask, col] = np.nan

    # 6. Engenharia de features de negócio
    df["total_energy_wh"] = df["appliances_wh"] + df["lights_wh"]
    df["hour_of_day"] = df["reading_timestamp"].dt.hour.astype("int32")
    df["day_of_week"] = df["reading_timestamp"].dt.dayofweek.astype("int32")
    df["is_weekend"] = df["day_of_week"].isin([5, 6])

    # Ordena as colunas para bater 1:1 com o schema do PostgreSQL
    df = df[PROCESSED_REQUIRED_COLUMNS]

    # 7. Gate de Saída e escrita Parquet
    validate_processed_data(df)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(output_path, index=False)
    size_mb = output_path.stat().st_size / (1024 * 1024)
    logger.info(
        f"Arquivo processado salvo com sucesso em '{output_path}' ({size_mb:.2f} MB)."
    )

    return df