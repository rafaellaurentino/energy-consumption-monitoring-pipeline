import logging
from pathlib import Path

def get_logger(name: str) -> logging.Logger:
    # 1. Define o caminho do arquivo de log na raiz do projeto
    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "pipeline.log"

    # 2. Cria ou recupera o logger pelo nome do módulo que o chamou
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    # 3. Evita duplicar saídas se get_logger() for chamado mais de uma vez
    if not logger.handlers:
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )

        # Handler para salvar em arquivo
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(formatter)

        # Handler para exibir no terminal
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

    return logger