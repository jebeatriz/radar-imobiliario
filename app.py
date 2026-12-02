
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# =====================================================
# CONFIGURACAO DA APLICACAO
# =====================================================

st.set_page_config(
    page_title="Radar Imobiliario",
    page_icon="🏡",
    layout="wide"
)

ARQUIVO_DADOS = Path(__file__).parent / "dados" / "terrenos.csv"

# =====================================================
# IDENTIDADE VISUAL
# =====================================================

st.title("🏡 Radar Imobiliario")
st.caption(
    "Inteligencia de mercado e prospeccao de terrenos "
    "a venda em todo o Brasil"
)

st.divider()

# =====================================================
# CARREGAMENTO DOS DADOS
# =====================================================

@st.cache_data
def carregar_dados():
    if not ARQUIVO_DADOS.exists():
        return pd.DataFrame()

    df = pd.read_csv(ARQUIVO_DADOS)

    colunas_numericas = [
        "area_m2",
        "area_hectares",
        "preco_brl",
        "preco_m2",
        "latitude",
        "longitude"
    ]

    for coluna in colunas_numericas:
        if coluna in df.columns:
            df[coluna] = pd.to_numeric(
                df[coluna], errors="coerce"
            )

    return df


try:
    dados = carregar_dados()
except Exception as erro:
    st.error(f"Erro ao carregar a base de dados: {erro}")
    st.stop()

# =====================================================
# VALIDACAO DA BASE
# =====================================================

if dados.empty:
    st.info(
        "A base de dados ainda nao possui terrenos cadastrados. "
        "Assim que os primeiros anuncios forem importados, "
        "os indicadores e graficos serao preenchidos."
    )

    st.metric("Terrenos cadastrados", 0)
    st.metric("Estados com anuncios", 0)
    st.metric("Preco medio", "N/D")

    st.subheader("Base de dados")
    st.caption("Estrutura preparada para receber novos anuncios.")

    st.stop()

# =====================================================
# PREPARACAO DOS DADOS
# =====================================================

for coluna in [
    "municipio",
    "estado",
    "fonte",
    "titulo",
    "descricao",
    "status_anuncio"
]:
    if coluna not in dados.columns:
        dados[coluna] = ""

for coluna in ["preco_brl", "area_m2"]:
    if coluna not in dados.columns:
        dados[coluna] = pd.NA

dados["preco_m2_calculado"] = (
    dados["preco_brl"] / dados["area_m2"]
)

dados["preco_hectare_calculado"] = (
    dados["preco_brl"] * 10000 / dados["area_m2"]
)

# =====================================================
# FILTROS
# =====================================================

st.sidebar.header("Filtros de pesquisa")

estados = sorted(
    dados["estado"].dropna().astype(str).unique()
)

estado_selecionado = st.sidebar.selectbox(
    "Estado",
    ["Todos"] + estados
)

if estado_selecionado == "Todos":
    dados_filtrados = dados.copy()
else:
    dados_filtrados = dados[
        dados["estado"].astype(str) == estado_selecionado
    ].copy()

municipios = sorted(
    dados_filtrados["municipio"].dropna().astype(str).unique()
)

municipio_selecionado = st.sidebar.selectbox(
    "Municipio",
    ["Todos"] + municipios
)

if municipio_selecionado != "Todos":
    dados_filtrados = dados_filtrados[
        dados_filtrados["municipio"].astype(str)
        == municipio_selecionado
    ]

# Pesquisa textual

palavra = st.sidebar.text_input(
    "Palavra-chave",
    placeholder="Ex.: industrial, rural, rodovia..."
)

if palavra:
    mascara = (
        dados_filtrados["titulo"].fillna("").astype(str)
        + " "
        + dados_filtrados["descricao"].fillna("").astype(str)
    ).str.contains(palavra, case=False, na=False)

    dados_filtrados = dados_filtrados[mascara]

# Filtro de preco

precos = dados_filtrados["preco_brl"].dropna()

if not precos.empty:
    preco_maximo = float(precos.max())

    limite_preco = st.sidebar.number_input(
        "Preco maximo (R$)",
        min_value=0.0,
        value=preco_maximo,
        step=10000.0
    )

    dados_filtrados = dados_filtrados[
        dados_filtrados["preco_brl"].isna()
        | (dados_filtrados["preco_brl"] <= limite_preco)
    ]

# Filtro de area

areas = dados_filtrados["area_m2"].dropna()

if not areas.empty:
    area_minima = float(areas.min())
    area_maxima = float(areas.max())

    limite_area = st.sidebar.number_input(
        "Area minima (m2)",
        min_value=0.0,
        value=area_minima,
        step=1000.0
    )

    dados_filtrados = dados_filtrados[
        dados_filtrados["area_m2"].isna()
        | (dados_filtrados["area_m2"] >= limite_area)
    ]

st.sidebar.divider()

if st.sidebar.button("Limpar filtros"):
    st.cache_data.clear()
    st.rerun()

# =====================================================
# INDICADORES
# =====================================================

st.subheader("Visao geral")

col1, col2, col3, col4 = st.columns(4)

total = len(dados_filtrados)

total_estados = dados_filtrados["estado"].nunique()

precos_validos = dados_filtrados["preco_brl"].dropna()
preco_medio = (
    precos_validos.mean()
    if not precos_validos.empty else None
)

areas_validas = dados_filtrados["area_m2"].dropna()
area_media = (
    areas_validas.mean()
    if not areas_validas.empty else None
)

col1.metric("Terrenos encontrados", total)

col2.metric("Estados", total_estados)

col3.metric(
    "Preco medio",
    f"R$ {preco_medio:,.2f}" if preco_medio is not None else "N/D"
)

col4.metric(
    "Area media",
    f"{area_media:,.0f} m2" if area_media is not None else "N/D"
)

st.divider()

# =====================================================
# ANALISE DE PRECOS
# =====================================================

st.subheader("Analise de mercado")

grafico1, grafico2 = st.columns(2)

with grafico1:
    st.markdown("**Distribuicao de precos**")

    dados_preco = dados_filtrados.dropna(
        subset=["preco_brl"]
    )

    if not dados_preco.empty:
        fig = px.histogram(
            dados_preco,
            x="preco_brl",
            nbins=20,
            labels={"preco_brl": "Preco (R$)"},
            title="Distribuicao dos valores anunciados"
        )

        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Sem dados de preco para apresentar.")

with grafico2:
    st.markdown("**Terrenos por estado**")

    distribuicao = (
        dados_filtrados["estado"]
        .value_counts()
        .reset_index()
    )

    distribuicao.columns = ["Estado", "Quantidade"]

    if not distribuicao.empty:
        fig = px.bar(
            distribuicao,
            x="Estado",
            y="Quantidade",
            title="Quantidade de anuncios por estado"
        )

        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Sem dados de localizacao.")

st.divider()

# =====================================================
# TABELA DE TERRENOS
# =====================================================

st.subheader("Terrenos encontrados")

colunas_exibicao = [
    "titulo",
    "municipio",
    "estado",
    "area_m2",
    "preco_brl",
    "fonte",
    "url_anuncio"
]

colunas_disponiveis = [
    c for c in colunas_exibicao
    if c in dados_filtrados.columns
]

st.dataframe(
    dados_filtrados[colunas_disponiveis],
    use_container_width=True,
    hide_index=True,
    column_config={
        "titulo": "Anuncio",
        "municipio": "Municipio",
        "estado": "UF",
        "area_m2": st.column_config.NumberColumn(
            "Area (m2)", format="%.2f"
        ),
        "preco_brl": st.column_config.NumberColumn(
            "Preco", format="R$ %.2f"
        ),
        "fonte": "Fonte",
        "url_anuncio": st.column_config.LinkColumn(
            "Link do anuncio"
        )
    }
)

# =====================================================
# EXPORTACAO
# =====================================================

csv_exportacao = dados_filtrados.to_csv(
    index=False
).encode("utf-8-sig")

st.download_button(
    label="📥 Exportar resultados em CSV",
    data=csv_exportacao,
    file_name="terrenos_filtrados.csv",
    mime="text/csv"
)

st.divider()

st.caption(
    "Radar Imobiliario | Inteligencia de mercado "
    "e prospeccao de terrenos | Versao inicial"
)
