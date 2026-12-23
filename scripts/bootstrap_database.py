"""Seed a new deployment once; preserve a database that already has observations."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from sqlalchemy import select
from sqlalchemy.orm import Session

import load
from models import FatoPreco
from pipeline import run_pipeline


def bootstrap():
    engine = load.get_engine()
    try:
        load.init_db(engine)
        with Session(engine) as session:
            has_data = session.scalar(select(FatoPreco.id).limit(1)) is not None
    finally:
        engine.dispose()
    if has_data:
        print('Base ANP existente; primeira carga dispensada.')
        return False
    result = run_pipeline()
    print('Primeira carga ANP:', result)
    return True


if __name__ == '__main__':
    bootstrap()
