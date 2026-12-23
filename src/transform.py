"""
Transformação: limpa e padroniza o CSV bruto da ANP com pandas,
deixando pronto para carga no modelo dimensional.

Colunas esperadas no CSV bruto da ANP (podem variar - ajustar
conforme o arquivo real baixado):
Regiao - Sigla; Estado - Sigla; Municipio; Revenda; CNPJ da Revenda;
Nome da Rua; Numero Rua; Complemento; Bairro; Cep; Produto;
Data da Coleta; Valor de Venda; Valor de Compra; Unidade de Medida;
Bandeira
"""
import logging
from pathlib import Path

import pandas as pd
import numpy as np

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

PROCESSED_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"

COLUNAS_RENOMEADAS = {
    "Regiao - Sigla": "regiao",
    "Estado - Sigla": "estado",
    "Municipio": "municipio",
    "Revenda": "razao_social",
    "CNPJ da Revenda": "cnpj",
    "Bandeira": "bandeira",
    "Produto": "produto",
    "Data da Coleta": "data_coleta",
    "Valor de Venda": "preco_venda",
    "Valor de Compra": "preco_compra",
    "Unidade de Medida": "unidade_medida",
}


def load_raw_csv(path: Path) -> pd.DataFrame:
    """Lê o CSV bruto. A ANP costuma usar ';' como separador e vírgula decimal."""
    df = pd.read_csv(path, sep=";", encoding="utf-8-sig" if _prefix(path) == b"\xef\xbb\xbf" else "latin1", decimal=",", dtype={"CNPJ da Revenda": "string"})
    logger.info(f"CSV bruto carregado: {len(df)} linhas, {len(df.columns)} colunas")
    return df


def _prefix(path):
    with path.open("rb") as source:
        return source.read(3)


def iter_raw_csv(path: Path, chunksize: int = 10000):
    """Bound memory usage when importing an entire monthly release."""
    yield from pd.read_csv(path, sep=";", encoding="utf-8-sig" if _prefix(path) == b"\xef\xbb\xbf" else "latin1",
                           decimal=",", dtype={"CNPJ da Revenda": "string"}, chunksize=chunksize)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Renomeia colunas, trata nulos e tipagem."""
    df = df.rename(columns=COLUNAS_RENOMEADAS)

    obrigatorias = {"data_coleta", "preco_venda", "municipio", "produto", "estado", "cnpj", "razao_social"}
    ausentes = obrigatorias - set(df.columns)
    if ausentes:
        raise ValueError("Colunas obrigatórias ausentes: " + ", ".join(sorted(ausentes)))

    colunas_esperadas = list(COLUNAS_RENOMEADAS.values())
    colunas_presentes = [c for c in colunas_esperadas if c in df.columns]
    df = df[colunas_presentes].copy()

    # tipagem
    if "data_coleta" in df:
        if not pd.api.types.is_datetime64_any_dtype(df["data_coleta"]):
            df["data_coleta"] = pd.to_datetime(df["data_coleta"], format="mixed", dayfirst=True, errors="coerce")
    for col in ("preco_venda", "preco_compra"):
        if col in df:
            df[col] = pd.to_numeric(df[col].astype("string").str.replace(",", ".", regex=False), errors="coerce")
            df[col] = df[col].replace([np.inf, -np.inf], np.nan)
    for col in ("municipio", "produto", "estado", "cnpj", "razao_social"):
        df[col] = df[col].astype("string").str.strip().replace("", pd.NA)

    # limpeza básica
    antes = len(df)
    df = df.dropna(subset=sorted(obrigatorias))
    df = df[df["preco_venda"] > 0].copy()
    df["estado"] = df["estado"].str.upper()
    ufs = set("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())
    df = df[df["estado"].isin(ufs)].copy()
    if "preco_compra" in df:
        df.loc[df["preco_compra"] < 0, "preco_compra"] = np.nan
    logger.info(f"Removidas {antes - len(df)} linhas com dados essenciais ausentes")

    df["municipio"] = df["municipio"].str.strip().str.title()
    df["produto"] = df["produto"].str.strip().str.title()
    if "cnpj" in df:
        df["cnpj"] = df["cnpj"].astype(str).str.strip()

    for col in ("regiao", "bandeira", "unidade_medida"):
        if col in df:
            df[col] = df[col].astype("string").str.strip().replace("", pd.NA)
    # CNPJ formatting changed in ANP files: punctuation must not create a new station.
    df["cnpj"] = df["cnpj"].str.replace(r"[./-]", "", regex=True)
    df = df.drop_duplicates(subset=["data_coleta", "estado", "municipio", "produto", "cnpj"], keep="first")
    logger.info(f"DataFrame final: {len(df)} linhas")
    return df


def save_processed(df: pd.DataFrame, filename: str) -> Path:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    dest = PROCESSED_DIR / filename
    df.to_parquet(dest, index=False)
    logger.info(f"Dados processados salvos em: {dest}")
    return dest


def run(raw_path: Path, output_filename: str = "precos_tratados.parquet") -> Path:
    df = load_raw_csv(raw_path)
    df = clean(df)
    return save_processed(df, output_filename)


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        raise SystemExit("Uso: python transform.py <caminho_para_csv_bruto>")
    run(Path(sys.argv[1]))
