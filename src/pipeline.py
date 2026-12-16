import time
from pathlib import Path

import pandas as pd

from src.database.load import load_to_postgres
from src.ingestion.extract import DATASET_URL, RAW_DATA_PATH, download_raw_data
from src.logger import get_logger
from src.transformation.clean import transform_energy_data

logger = get_logger(__name__)

PROCESSED_DATA_PATH = Path("data/processed/energy_cleaned.parquet")


def run_pipeline(
    dataset_url: str = DATASET_URL,
    raw_path: Path = RAW_DATA_PATH,
    processed_path: Path = PROCESSED_DATA_PATH,
) -> None:
    """
    Orquestra o pipeline ETL completo:
    1. Extract: baixa o CSV bruto (idempotente)
    2. Transform & Validate: limpa, saneia sensores, gera features e salva Parquet
    3. Load: realiza UPSERT idempotente no PostgreSQL
    """
    pipeline_start = time.perf_counter()
    logger.info("=" * 65)
    logger.info("INICIANDO PIPELINE ETL: ENERGY CONSUMPTION MONITORING")
    logger.info("=" * 65)

    try:
        # ------------------------------------------------------------------
        # ETAPA 1: EXTRACT
        # ------------------------------------------------------------------
        t0 = time.perf_counter()
        logger.info("[1/3] Etapa de Extração (Extract)...")
        csv_path = download_raw_data(url=dataset_url, output_path=raw_path)
        extract_elapsed = time.perf_counter() - t0
        logger.info(f"[1/3] Extração concluída em {extract_elapsed:.2f}s.")

        # ------------------------------------------------------------------
        # ETAPA 2: TRANSFORM & VALIDATE
        # ------------------------------------------------------------------
        t0 = time.perf_counter()
        logger.info("[2/3] Etapa de Transformação e Validação (Transform)...")
        raw_df = pd.read_csv(csv_path)
        clean_df = transform_energy_data(raw_df=raw_df, output_path=processed_path)
        transform_elapsed = time.perf_counter() - t0
        logger.info(f"[2/3] Transformação concluída em {transform_elapsed:.2f}s.")

        # ------------------------------------------------------------------
        # ETAPA 3: LOAD
        # ------------------------------------------------------------------
        t0 = time.perf_counter()
        logger.info("[3/3] Etapa de Carga no PostgreSQL (Load)...")
        rows_loaded = load_to_postgres(df=clean_df)
        load_elapsed = time.perf_counter() - t0
        logger.info(f"[3/3] Carga concluída em {load_elapsed:.2f}s.")

        # ------------------------------------------------------------------
        # RESUMO FINAL DE EXECUÇÃO
        # ------------------------------------------------------------------
        total_elapsed = time.perf_counter() - pipeline_start
        logger.info("-" * 65)
        logger.info("PIPELINE FINALIZADO COM SUCESSO!")
        logger.info(f"Registros processados/carregados : {rows_loaded}")
        logger.info(f"Tempo Extract                    : {extract_elapsed:.2f}s")
        logger.info(f"Tempo Transform & Validate       : {transform_elapsed:.2f}s")
        logger.info(f"Tempo Load (PostgreSQL UPSERT)   : {load_elapsed:.2f}s")
        logger.info(f"Tempo Total de Execução          : {total_elapsed:.2f}s")
        logger.info("=" * 65)

    except Exception as exc:
        total_elapsed = time.perf_counter() - pipeline_start
        logger.critical(
            f"PIPELINE ABORTADO APÓS {total_elapsed:.2f}s DEVIDO A ERRO: {exc}"
        )
        raise


if __name__ == "__main__":
    run_pipeline()