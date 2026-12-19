"""
Dashboard Streamlit — ANP Flow (versão completa)

Roda com dados de exemplo por padrão (data/processed/precos_exemplo.parquet).
Quando o pipeline real estiver rodando, troque `carregar_dados()` para ler
do Postgres ou consumir a API.

Rodar: streamlit run streamlit_app.py
"""
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

BASE_DIR = Path(__file__).parent

st.set_page_config(
    page_title="ANP Flow — Preços de Combustíveis",
    page_icon="⛽",
    layout="wide",
)

CORES = {
    "Gasolina Comum": "#22D3EE",
    "Etanol": "#A78BFA",
    "Diesel S10": "#F472B6",
    "GLP P13": "#34D399",
}

st.markdown("""
<style>
    [data-testid="stMetricValue"] { font-size: 1.7rem; }
    [data-testid="stMetricDelta"] svg { display: none; }
    .stTabs [data-baseweb="tab"] { font-size: 0.95rem; padding: 8px 16px; }
    div[data-testid="stExpander"] { border: 1px solid #1E293B; border-radius: 8px; }
</style>
""", unsafe_allow_html=True)


@st.cache_data
def carregar_dados() -> pd.DataFrame:
    return pd.read_parquet(BASE_DIR / "data" / "processed" / "precos_exemplo.parquet")


@st.cache_data
def carregar_geojson() -> dict:
    with open(BASE_DIR / "data" / "geo" / "brazil_states.geojson", encoding="utf-8") as f:
        return json.load(f)


def variacao_percentual(df: pd.DataFrame) -> float | None:
    """Compara o preço médio da 2ª metade do período vs a 1ª metade."""
    if df.empty:
        return None
    datas_ordenadas = sorted(df["data"].unique())
    if len(datas_ordenadas) < 2:
        return None
    meio = datas_ordenadas[len(datas_ordenadas) // 2]
    primeira_metade = df[df["data"] < meio]["preco_venda"].mean()
    segunda_metade = df[df["data"] >= meio]["preco_venda"].mean()
    if pd.isna(primeira_metade) or primeira_metade == 0:
        return None
    return (segunda_metade - primeira_metade) / primeira_metade * 100


df = carregar_dados()

# ---------------- Sidebar ----------------
st.sidebar.title("⛽ ANP Flow")
st.sidebar.caption("Painel de Preços de Combustíveis")
st.sidebar.divider()

produtos = sorted(df["produto"].unique())
produto_sel = st.sidebar.multiselect("Produto", produtos, default=produtos)

estados = sorted(df["estado"].unique())
estado_sel = st.sidebar.multiselect("Estado", estados, default=estados)

periodo = st.sidebar.date_input(
    "Período", value=(df["data"].min(), df["data"].max())
)

st.sidebar.divider()
st.sidebar.caption("Fonte: Série Histórica de Preços de Combustíveis e de GLP — ANP")

df_filtrado = df[
    df["produto"].isin(produto_sel)
    & df["estado"].isin(estado_sel)
    & (df["data"] >= pd.Timestamp(periodo[0]))
    & (df["data"] <= pd.Timestamp(periodo[1]))
].copy()

st.title("Painel de Preços de Combustíveis")

if df_filtrado.empty:
    st.warning("Nenhum dado para os filtros selecionados.")
    st.stop()

# ---------------- KPIs com variação ----------------
variacao = variacao_percentual(df_filtrado)
col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "Preço médio", f"R$ {df_filtrado['preco_venda'].mean():.2f}",
    delta=f"{variacao:+.1f}% no período" if variacao is not None else None,
    delta_color="inverse",
)
col2.metric("Preço mínimo", f"R$ {df_filtrado['preco_venda'].min():.2f}")
col3.metric("Preço máximo", f"R$ {df_filtrado['preco_venda'].max():.2f}")
col4.metric("Registros", f"{len(df_filtrado):,}".replace(",", "."))

st.divider()

# ---------------- Abas ----------------
aba_geral, aba_regional, aba_rankings, aba_dados = st.tabs(
    ["📈 Visão Geral", "🗺️ Comparativo Regional", "🏆 Rankings & Anomalias", "📋 Dados Detalhados"]
)

# --- Aba 1: Visão Geral ---
with aba_geral:
    st.subheader("Evolução do preço médio ao longo do tempo")
    evolucao = df_filtrado.groupby(["data", "produto"])["preco_venda"].mean().reset_index()
    fig_linha = px.line(
        evolucao, x="data", y="preco_venda", color="produto",
        template="plotly_dark", color_discrete_map=CORES,
    )
    fig_linha.update_layout(
        plot_bgcolor="#0E1117", paper_bgcolor="#0E1117",
        legend_title_text="", margin=dict(t=10), height=380,
    )
    st.plotly_chart(fig_linha, use_container_width=True)

    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Preço médio por bandeira")
        por_bandeira = (
            df_filtrado.groupby("bandeira")["preco_venda"].mean()
            .sort_values().reset_index()
        )
        fig_b = px.bar(
            por_bandeira, x="preco_venda", y="bandeira", orientation="h",
            template="plotly_dark", color_discrete_sequence=["#22D3EE"],
        )
        fig_b.update_layout(
            plot_bgcolor="#0E1117", paper_bgcolor="#0E1117",
            margin=dict(t=10), xaxis_title="", yaxis_title="", height=320,
        )
        st.plotly_chart(fig_b, use_container_width=True)

    with col_b:
        st.subheader("Distribuição de preços por produto")
        fig_box = px.box(
            df_filtrado, x="produto", y="preco_venda", color="produto",
            template="plotly_dark", color_discrete_map=CORES,
        )
        fig_box.update_layout(
            plot_bgcolor="#0E1117", paper_bgcolor="#0E1117",
            showlegend=False, margin=dict(t=10), xaxis_title="", height=320,
        )
        st.plotly_chart(fig_box, use_container_width=True)

# --- Aba 2: Comparativo Regional (mapa) ---
with aba_regional:
    st.subheader("Preço médio por estado")
    geojson = carregar_geojson()
    por_estado = df_filtrado.groupby("estado")["preco_venda"].mean().reset_index()

    fig_mapa = px.choropleth(
        por_estado, geojson=geojson, locations="estado",
        featureidkey="properties.sigla", color="preco_venda",
        color_continuous_scale=["#164E63", "#22D3EE"],
        template="plotly_dark",
    )
    fig_mapa.update_geos(fitbounds="locations", visible=False)
    fig_mapa.update_layout(
        plot_bgcolor="#0E1117", paper_bgcolor="#0E1117",
        margin=dict(t=10, l=0, r=0, b=0), height=480,
        coloraxis_colorbar_title="R$",
    )
    st.plotly_chart(fig_mapa, use_container_width=True)

    st.subheader("Preço médio por região")
    por_regiao = (
        df_filtrado.groupby("regiao")["preco_venda"].mean()
        .sort_values(ascending=False).reset_index()
    )
    fig_regiao = px.bar(
        por_regiao, x="regiao", y="preco_venda",
        template="plotly_dark", color_discrete_sequence=["#34D399"],
    )
    fig_regiao.update_layout(
        plot_bgcolor="#0E1117", paper_bgcolor="#0E1117",
        margin=dict(t=10), xaxis_title="", yaxis_title="R$", height=320,
    )
    st.plotly_chart(fig_regiao, use_container_width=True)

# --- Aba 3: Rankings & Anomalias ---
with aba_rankings:
    st.subheader("Maiores variações no período (por estado + produto)")

    datas_ordenadas = sorted(df_filtrado["data"].unique())
    if len(datas_ordenadas) >= 2:
        meio = datas_ordenadas[len(datas_ordenadas) // 2]
        primeira = (
            df_filtrado[df_filtrado["data"] < meio]
            .groupby(["estado", "produto"])["preco_venda"].mean()
        )
        segunda = (
            df_filtrado[df_filtrado["data"] >= meio]
            .groupby(["estado", "produto"])["preco_venda"].mean()
        )
        variacoes = (
            pd.concat([primeira.rename("preco_inicial"), segunda.rename("preco_final")], axis=1)
            .dropna()
            .reset_index()
        )
        variacoes["variacao_%"] = (
            (variacoes["preco_final"] - variacoes["preco_inicial"]) / variacoes["preco_inicial"] * 100
        ).round(2)

        col_alta, col_baixa = st.columns(2)
        with col_alta:
            st.markdown("**🔺 Maiores altas**")
            st.dataframe(
                variacoes.sort_values("variacao_%", ascending=False).head(5)
                [["estado", "produto", "preco_inicial", "preco_final", "variacao_%"]],
                use_container_width=True, hide_index=True,
            )
        with col_baixa:
            st.markdown("**🔻 Maiores quedas**")
            st.dataframe(
                variacoes.sort_values("variacao_%").head(5)
                [["estado", "produto", "preco_inicial", "preco_final", "variacao_%"]],
                use_container_width=True, hide_index=True,
            )
    else:
        st.info("Selecione um período maior para calcular variações.")

    st.divider()
    st.subheader("Preços fora do padrão (outliers)")
    st.caption("Registros com preço acima de 2 desvios-padrão da média do próprio produto no período selecionado.")

    stats_produto = df_filtrado.groupby("produto")["preco_venda"].agg(["mean", "std"]).reset_index()
    df_outliers = df_filtrado.merge(stats_produto, on="produto")
    df_outliers["limite_superior"] = df_outliers["mean"] + 2 * df_outliers["std"]
    outliers = df_outliers[df_outliers["preco_venda"] > df_outliers["limite_superior"]]

    if outliers.empty:
        st.success("Nenhum outlier encontrado nos filtros atuais.")
    else:
        st.dataframe(
            outliers[["data", "estado", "municipio", "produto", "bandeira", "preco_venda"]]
            .sort_values("preco_venda", ascending=False),
            use_container_width=True, hide_index=True,
        )

# --- Aba 4: Dados Detalhados ---
with aba_dados:
    st.subheader("Dados detalhados")
    st.dataframe(
        df_filtrado.sort_values("data", ascending=False),
        use_container_width=True, hide_index=True,
    )
    st.download_button(
        "⬇️ Baixar CSV filtrado",
        df_filtrado.to_csv(index=False).encode("utf-8"),
        file_name="precos_filtrados.csv",
        mime="text/csv",
    )
