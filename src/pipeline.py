"""Real ANP import, runnable independently of the HTTP service."""
import argparse
from datetime import datetime, timezone
import logging
import os

import config
from sqlalchemy import text
from sqlalchemy.orm import Session

import extract
import load
from models import PipelineRun
from sources import discover_monthly_sources
import transform

logger = logging.getLogger(__name__)
LOCK_ID = 41380701


def utcnow():
    return datetime.now(timezone.utc)


def process_sources(urls, session=None):
    counts = dict(source_count=len(urls), rows_read=0, rows_valid=0, rows_inserted=0)
    for url in urls:
        path = extract.download_csv(url)
        valid_for_source = 0
        try:
            for chunk in transform.iter_raw_csv(path):
                counts['rows_read'] += len(chunk)
                cleaned = transform.clean(chunk)
                counts['rows_valid'] += len(cleaned)
                valid_for_source += len(cleaned)
                if session is not None:
                    counts['rows_inserted'] += load.load_dataframe(cleaned, session)
            if not valid_for_source:
                raise ValueError('Um dos arquivos não contém observações válidas; carga cancelada.')
        finally:
            path.unlink(missing_ok=True)
    return counts


def run_pipeline(dry_run=False):
    """Commit the whole release atomically, or preserve the previous dataset."""
    override = os.getenv('ANP_CSV_URL', '').strip()
    urls = [override] if override else discover_monthly_sources()
    if dry_run:
        return dict(status='validated', **process_sources(urls))
    engine = load.get_engine()
    run_id = None
    try:
        load.init_db(engine)
        with Session(engine) as data_session, data_session.begin():
            if engine.dialect.name == 'postgresql':
                acquired = data_session.execute(text('SELECT pg_try_advisory_xact_lock(:key)'), {'key': LOCK_ID}).scalar()
                if not acquired:
                    raise RuntimeError('Já existe uma carga ANP em execução.')
            with Session(engine) as history:
                run = PipelineRun(status='running', started_at=utcnow(), source_count=len(urls))
                history.add(run)
                history.commit()
                run_id = run.id
            counts = process_sources(urls, data_session)
            run = data_session.get(PipelineRun, run_id)
            for key, value in counts.items():
                setattr(run, key, value)
            run.status = 'completed'
            run.finished_at = utcnow()
        return dict(id=run_id, status='completed', **counts)
    except Exception as exc:
        if run_id is not None:
            with Session(engine) as history:
                run = history.get(PipelineRun, run_id)
                run.status = 'failed'
                run.finished_at = utcnow()
                # Do not persist credentials, request URLs, or driver messages.
                run.error_code = type(exc).__name__
                history.commit()
        raise
    finally:
        engine.dispose()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Importar o último mês completo da ANP.')
    parser.add_argument('--dry-run', action='store_true', help='Baixar e validar sem acessar o banco.')
    parser.add_argument('--schedule', action='store_true', help='Executar às segundas às 08h (America/Recife).')
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    if args.schedule:
        if args.dry_run:
            parser.error('--schedule e --dry-run não podem ser combinados')
        from apscheduler.schedulers.blocking import BlockingScheduler
        scheduler = BlockingScheduler(timezone='America/Recife')
        scheduler.add_job(run_pipeline, 'cron', day_of_week='mon', hour=8, max_instances=1)
        scheduler.start()
    else:
        print(run_pipeline(dry_run=args.dry_run))
