"""Stream a CSV to a temporary file, publishing only complete downloads."""
from uuid import uuid4
import logging
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import config
import requests

logger = logging.getLogger(__name__)
RAW_DIR = Path(__file__).resolve().parent.parent / 'data' / 'raw'
MAX_BYTES = 512 * 1024 * 1024


def download_csv(url: str, filename: str | None = None) -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    filename = filename or f'anp_{uuid4().hex}.csv'
    if Path(filename).name != filename:
        raise ValueError('O nome do arquivo deve ser simples, sem diretórios.')
    dest = RAW_DIR / filename
    temporary = None
    try:
        with requests.get(url, stream=True, timeout=(10, 60)) as response:
            response.raise_for_status()
            if int(response.headers.get('Content-Length', 0)) > MAX_BYTES:
                raise ValueError('CSV excede o limite de download.')
            size = 0
            with NamedTemporaryFile(dir=RAW_DIR, suffix='.part', delete=False) as output:
                temporary = Path(output.name)
                for block in response.iter_content(chunk_size=1024 * 1024):
                    size += len(block)
                    if size > MAX_BYTES:
                        raise ValueError('CSV excede o limite de download.')
                    output.write(block)
        if size == 0:
            raise ValueError('A ANP retornou um arquivo vazio.')
        temporary.replace(dest)
        logger.info('CSV recebido: %s bytes', size)
        return dest
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


if __name__ == '__main__':
    url = os.getenv('ANP_CSV_URL')
    if not url:
        raise SystemExit('Defina ANP_CSV_URL ou use python src/pipeline.py para descoberta automática.')
    download_csv(url)
