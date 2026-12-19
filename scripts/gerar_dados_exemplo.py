"""
Gera um dataset sintético no formato dos dados tratados da ANP,
apenas para demonstração do dashboard Streamlit sem depender
do banco de dados real ainda estar populado.
"""
import numpy as np
import pandas as pd
from pathlib import Path

np.random.seed(42)

ESTADOS = {
    "PE": ("Nordeste", ["Recife", "Olinda", "Caruaru"]),
    "SP": ("Sudeste", ["São Paulo", "Campinas", "Santos"]),
    "RJ": ("Sudeste", ["Rio de Janeiro", "Niterói"]),
    "BA": ("Nordeste", ["Salvador", "Feira de Santana"]),
    "RS": ("Sul", ["Porto Alegre", "Caxias do Sul"]),
    "MG": ("Sudeste", ["Belo Horizonte", "Uberlândia"]),
}
PRODUTOS = {
    "Gasolina Comum": 6.10,
    "Etanol": 4.30,
    "Diesel S10": 6.30,
    "GLP P13": 110.00,
}
BANDEIRAS = ["Petrobras", "Shell", "Ipiranga", "Bandeira Branca", "Raízen"]

datas = pd.date_range("2026-01-05", "2026-07-13", freq="W-MON")

linhas = []
for data in datas:
    for estado, (regiao, municipios) in ESTADOS.items():
        for produto, preco_base in PRODUTOS.items():
            for _ in range(np.random.randint(3, 6)):
                municipio = np.random.choice(municipios)
                bandeira = np.random.choice(BANDEIRAS)
                variacao_regional = {"PE": 0.02, "SP": -0.03, "RJ": 0.04, "BA": 0.01, "RS": 0.0, "MG": -0.01}[estado]
                tendencia = (data - datas[0]).days / 365 * 0.15  # leve alta ao longo do ano
                ruido = np.random.normal(0, 0.05)
                preco = preco_base * (1 + variacao_regional + tendencia + ruido)

                linhas.append({
                    "data": data,
                    "regiao": regiao,
                    "estado": estado,
                    "municipio": municipio,
                    "produto": produto,
                    "bandeira": bandeira,
                    "preco_venda": round(preco, 3),
                })

df = pd.DataFrame(linhas)
destino = Path(__file__).resolve().parent.parent / "data" / "processed" / "precos_exemplo.parquet"
destino.parent.mkdir(parents=True, exist_ok=True)
df.to_parquet(destino, index=False)
print(f"Dataset sintético gerado: {len(df)} linhas")
print(df.head())
