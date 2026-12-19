"""
Extração: baixa o CSV mais recente da Série Histórica de Preços
de Combustíveis da ANP e salva em data/raw/.

OBS: a ANP não tem endpoint de API estável para o CSV mais recente,
então este módulo baixa a partir de uma URL configurada em .env
(a URL do arquivo é atualizada semanalmente pela ANP - veja README
para instruções de como pegar o link mais recente).
"""
import os
import logging
from datetime import datetime
from pathlib import Path

import config  # Load .env for standalone execution.

import requests

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


def download_csv(url: str, filename: str | None = None) -> Path:
    """Baixa o CSV da URL fornecida e salva em data/raw/."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    if filename is None:
        filename = f"anp_precos_{datetime.now().strftime('%Y%m%d')}.csv"

    dest = RAW_DIR / filename

    logger.info(f"Baixando dados de: {url}")
    response = requests.get(url, timeout=60)
    response.raise_for_status()

    dest.write_bytes(response.content)
    logger.info(f"Arquivo salvo em: {dest}")
    return dest


if __name__ == "__main__":
    url = os.getenv("ANP_CSV_URL")
    if not url:
        raise SystemExit(
            "Defina a variável de ambiente ANP_CSV_URL com o link do CSV "
            "(veja README.md para instruções)."
        )
    download_csv(url)
