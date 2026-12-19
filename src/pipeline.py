"""
Orquestração: roda o pipeline completo (extract -> transform -> load)
e permite agendamento automático via APScheduler.

Uso manual:
    python pipeline.py

Uso agendado (fica rodando e executa toda segunda-feira às 8h,
dia seguinte à atualização semanal da ANP):
    python pipeline.py --schedule
"""
import logging
import os
import sys
from datetime import datetime

import config  # Load .env before importing database consumers.

from apscheduler.schedulers.blocking import BlockingScheduler

import extract
import transform
import load

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def run_pipeline():
    logger.info("=== Iniciando pipeline ANP ===")

    url = os.getenv("ANP_CSV_URL")
    if not url:
        raise ValueError("ANP_CSV_URL não definida. Configure o arquivo .env.")

    raw_path = extract.download_csv(url)
    processed_path = transform.run(raw_path)
    load.run(processed_path)

    logger.info("=== Pipeline concluído com sucesso ===")


if __name__ == "__main__":
    if "--schedule" in sys.argv:
        scheduler = BlockingScheduler()
        # toda segunda-feira às 08:00
        scheduler.add_job(run_pipeline, "cron", day_of_week="mon", hour=8)
        logger.info("Scheduler iniciado. Pipeline agendado para segundas às 08:00.")
        run_pipeline()  # roda uma vez imediatamente também
        scheduler.start()
    else:
        run_pipeline()
