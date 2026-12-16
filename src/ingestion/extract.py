from pathlib import Path
import requests
from src.logger import get_logger

# Inicializa o logger específico deste módulo
logger = get_logger(__name__)

DATASET_URL = "https://archive.ics.uci.edu/ml/machine-learning-databases/00374/energydata_complete.csv"
RAW_DATA_PATH = Path("data/raw/energydata_complete.csv")


def download_raw_data(url: str = DATASET_URL, output_path: Path = RAW_DATA_PATH) -> Path:
    """
    Baixa o dataset bruto da UCI e salva na camada raw,
    garantindo idempotência e rastreabilidade via logs.
    """
    if output_path.exists():
        logger.info(
            f"Arquivo ja existe em '{output_path}'. Download ignorado"
        )
        return output_path

    output_path.parent.mkdir(parents=True, exist_ok=True)
 
    logger.info(f"Iniciando download do dataset em: {url}")

    try:
        
        response = requests.get(url, timeout=30)
        response.raise_for_status()

        
        output_path.write_bytes(response.content)

        file_size_mb = output_path.stat().st_size / (1024 * 1024)

        logger.info(
            f"Dataset baixado com sucesso para '{output_path}' "
            f'({file_size_mb:.2f} MB).'
        )

    except requests.exceptions.RequestException as e:
        logger.error(f'Erro ao baixar dataset: {e}')
        raise

    return output_path


if __name__ == "__main__":
    download_raw_data()