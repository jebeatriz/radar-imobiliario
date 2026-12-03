from __future__ import annotations

from pathlib import Path
import json
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parent
ARQUIVO_TERRENOS = ROOT / "dados" / "terrenos.csv"
ARQUIVO_CONFIG = ROOT / "dados" / "configuracao_busca.csv"

st.set_page_config(
    page_title="Radar Imobiliário",
    page_icon="🏡",
    layout="wide",
)

st.title("🏡 Radar Imobiliário")
st.caption("Painel de oportunidades imobiliárias | Dados importados de fontes identificadas")
st.divider()


@st.cache_data
def carregar_csv(caminho: str) -> pd.DataFrame:
    arquivo = Path(caminho)
    if not arquivo.exists():
        return pd.DataFrame()
    try:
        return pd.read_csv(arquivo, dtype=str, encoding="utf-8-sig").fillna("")
    except UnicodeDecodeError:
        return pd.read_csv(arquivo, dtype=str).fillna("")


def numero(coluna: pd.Series) -> pd.Series:
    return pd.to_numeric(coluna.astype(str).str.replace(",", ".", regex=False), errors="coerce")


def dinheiro(valor: object) -> str:
    try:
        n = float(valor)
        return "R$ " + f"{n:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except (TypeError, ValueError):
        return "Não informado"


def area_formatada(valor: object) -> str:
    try:
        n = float(valor)
        return f"{n:,.0f} m²".replace(",", ".")
    except (TypeError, ValueError):
        return "Área não informada"


def carregar_dados() -> tuple[pd.DataFrame, pd.DataFrame]:
    dados = carregar_csv(str(ARQUIVO_TERRENOS))
    config = carregar_csv(str(ARQUIVO_CONFIG))
    return dados, config


# Busca de anúncios em sites imobiliários via Google Programmable Search Engine.
st.subheader("Buscar oportunidades na web")
st.caption("Pesquisa anúncios nos sites cadastrados no mecanismo Google. Os resultados e os links pertencem aos sites de origem.")

with st.form("form_busca_web"):
    b1, b2, b3 = st.columns(3)
    with b1:
        tipo_web = st.selectbox("Tipo de imóvel", ["Terreno", "Área industrial", "Área comercial", "Gleba", "Fazenda", "Área rural", "Galpão", "Outro"])
        municipio_web = st.text_input("Município ou região", placeholder="Ex.: Araucária")
    with b2:
        estado_web = st.selectbox("Estado", ["Qualquer", "PR", "SC", "RS", "SP", "MG", "GO", "MT", "MS", "BA", "PE", "Outro"])
        area_min_web = st.number_input("Área mínima (m²)", min_value=0, value=0, step=10000)
    with b3:
        area_max_web = st.number_input("Área máxima (m²; 0 = sem limite)", min_value=0, value=0, step=10000)
        preco_max_web = st.number_input("Preço máximo (R$; 0 = sem limite)", min_value=0, value=0, step=100000)
    palavras_web = st.text_input("Características desejadas", placeholder="Ex.: acesso rodoviário, zoneamento industrial, frente para rodovia")
    executar_web = st.form_submit_button("Pesquisar anúncios", type="primary")

if executar_web:
    termos = [tipo_web]
    if municipio_web.strip():
        termos.append(municipio_web.strip())
    if estado_web != "Qualquer":
        termos.append(estado_web)
    if area_min_web > 0:
        termos.append(f"área mínima {area_min_web} m²")
    if area_max_web > 0:
        termos.append(f"área máxima {area_max_web} m²")
    if preco_max_web > 0:
        termos.append(f"preço até R$ {preco_max_web}")
    if palavras_web.strip():
        termos.append(palavras_web.strip())
    consulta_web = " ".join(termos)
    consulta_json = json.dumps(consulta_web, ensure_ascii=False)
    cx_json = json.dumps("c5409b643755144a5")
    html_busca = f"""
    <div id="radar-google-search">
      <div class="gcse-search" data-gname="radarSearch"></div>
    </div>
    <script>
      window.__gcse = {{
        parsetags: 'onload',
        callback: function() {{
          try {{
            var el = google.search.cse.element.getElement('radarSearch');
            if (el) el.execute({consulta_json});
          }} catch (e) {{
            document.getElementById('radar-google-search').innerText =
              'Não foi possível iniciar a busca automaticamente. Digite os termos na caixa de pesquisa.';
          }}
        }}
      }};
    </script>
    <script async src="https://cse.google.com/cse.js?cx=c5409b643755144a5"></script>
    """
    components.html(html_busca, height=850, scrolling=True)
    st.caption("Observação: área e preço são enviados como termos de pesquisa. A confirmação desses valores deve ser feita na página do anúncio.")

st.divider()

df, config = carregar_dados()

if df.empty:
    st.warning("Ainda não há imóveis na base terrenos.csv. Importe uma lista de uma fonte para começar.")
    st.stop()

colunas_necessarias = [
    "fonte", "url_anuncio", "titulo", "descricao", "tipo_terreno",
    "finalidade", "municipio", "estado", "bairro", "endereco",
    "area_m2", "area_hectares", "preco_brl", "preco_m2",
    "data_coleta", "status_anuncio", "observacoes"
]
for coluna in colunas_necessarias:
    if coluna not in df.columns:
        df[coluna] = ""

df["area_num"] = numero(df["area_m2"])
df["preco_num"] = numero(df["preco_brl"])
df["preco_m2_num"] = numero(df["preco_m2"])
df["municipio"] = df["municipio"].astype(str).str.strip()
df["estado"] = df["estado"].astype(str).str.strip().str.upper()
df["fonte"] = df["fonte"].astype(str).str.strip()
df["tipo_terreno"] = df["tipo_terreno"].astype(str).str.strip()

# Critérios cadastrados: cada linha ativa é uma pesquisa independente.
def ativo(valor: object) -> bool:
    return str(valor).strip().lower() in {"sim", "s", "true", "1", "ativo"}


def atende_config(linha: pd.Series, pesquisa: pd.Series) -> bool:
    if str(linha["estado"]).upper() != str(pesquisa.get("estado", "")).upper():
        return False
    if str(linha["municipio"]).strip().casefold() != str(pesquisa.get("municipio", "")).strip().casefold():
        return False
    area_min = pd.to_numeric(pesquisa.get("area_min_m2", ""), errors="coerce")
    area_max = pd.to_numeric(pesquisa.get("area_max_m2", ""), errors="coerce")
    area = linha["area_num"]
    if pd.notna(area_min) and (pd.isna(area) or area < area_min):
        return False
    if pd.notna(area_max) and area_max > 0 and (pd.isna(area) or area > area_max):
        return False
    tipo = str(pesquisa.get("classificacao", "")).lower()
    descricao_tipo = (str(linha["tipo_terreno"]) + " " + str(linha["descricao"])).lower()
    if tipo == "industrial" and not any(t in descricao_tipo for t in ["industrial", "terreno"]):
        return False
    if tipo == "rural" and not any(t in descricao_tipo for t in ["rural", "fazenda", "gleba", "sítio", "sitio"]):
        return False
    return True


pesquisas_ativas = config[config["ativo"].apply(ativo)].copy() if not config.empty and "ativo" in config.columns else pd.DataFrame()
if not pesquisas_ativas.empty:
    df["aderencia_config"] = df.apply(
        lambda imovel: any(atende_config(imovel, pesquisa) for _, pesquisa in pesquisas_ativas.iterrows()),
        axis=1,
    )
else:
    df["aderencia_config"] = False

st.subheader("Visão geral")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Imóveis na base", f"{len(df):,}".replace(",", "."))
k2.metric("Municípios", str(df["municipio"].replace("", pd.NA).nunique()))
k3.metric("Fontes", str(df["fonte"].replace("", pd.NA).nunique()))
k4.metric("Aderentes às pesquisas", str(int(df["aderencia_config"].sum())))

with st.expander("Pesquisas configuradas", expanded=False):
    if pesquisas_ativas.empty:
        st.info("Nenhuma pesquisa ativa cadastrada em configuracao_busca.csv.")
    else:
        mostrar = [c for c in ["busca_id", "estado", "municipio", "classificacao", "area_min_m2", "area_max_m2", "preco_min_brl", "preco_max_brl", "palavras_chave"] if c in pesquisas_ativas.columns]
        st.dataframe(pesquisas_ativas[mostrar], use_container_width=True, hide_index=True)

st.divider()
st.subheader("Consultar imóveis")

f1, f2, f3, f4 = st.columns(4)
with f1:
    estados = ["Todos"] + sorted([x for x in df["estado"].unique() if x])
    estado_sel = st.selectbox("Estado", estados)
with f2:
    municipios_base = df if estado_sel == "Todos" else df[df["estado"] == estado_sel]
    municipios = ["Todos"] + sorted([x for x in municipios_base["municipio"].unique() if x])
    municipio_sel = st.selectbox("Município", municipios)
with f3:
    tipos = ["Todos"] + sorted([x for x in df["tipo_terreno"].unique() if x])
    tipo_sel = st.selectbox("Tipo de imóvel", tipos)
with f4:
    fontes = ["Todas"] + sorted([x for x in df["fonte"].unique() if x])
    fonte_sel = st.selectbox("Fonte", fontes)

f5, f6, f7 = st.columns(3)
with f5:
    area_min_filtro = st.number_input("Área mínima (m²)", min_value=0, value=0, step=1000)
with f6:
    preco_max_filtro = st.number_input("Preço máximo (R$; 0 = sem limite)", min_value=0, value=0, step=50000)
with f7:
    apenas_aderentes = st.checkbox("Somente imóveis aderentes às pesquisas cadastradas", value=False)

resultado = df.copy()
if estado_sel != "Todos":
    resultado = resultado[resultado["estado"] == estado_sel]
if municipio_sel != "Todos":
    resultado = resultado[resultado["municipio"] == municipio_sel]
if tipo_sel != "Todos":
    resultado = resultado[resultado["tipo_terreno"] == tipo_sel]
if fonte_sel != "Todas":
    resultado = resultado[resultado["fonte"] == fonte_sel]
if area_min_filtro > 0:
    resultado = resultado[resultado["area_num"] >= area_min_filtro]
if preco_max_filtro > 0:
    resultado = resultado[(resultado["preco_num"].isna()) | (resultado["preco_num"] <= preco_max_filtro)]
if apenas_aderentes:
    resultado = resultado[resultado["aderencia_config"]]

st.write(f"**{len(resultado)} imóvel(is) encontrado(s) com os filtros selecionados.**")

if resultado.empty:
    st.info("Nenhum imóvel corresponde aos filtros. Tente ampliar os critérios.")
else:
    ordenacao = resultado.sort_values("area_num", ascending=False, na_position="last")
    for _, imovel in ordenacao.iterrows():
        local = f"{imovel['municipio']}/{imovel['estado']}"
        titulo = imovel["titulo"] or f"{imovel['tipo_terreno']} - {local}"
        with st.container(border=True):
            a, b, c = st.columns([3, 1, 1])
            with a:
                st.markdown(f"**{titulo}**")
                st.caption(f"{local} · {imovel['bairro']} · Fonte: {imovel['fonte']}")
            with b:
                st.metric("Área", area_formatada(imovel["area_m2"]))
            with c:
                st.metric("Preço anunciado", dinheiro(imovel["preco_brl"]))
            d, e, f = st.columns(3)
            d.write(f"**Preço/m²:** {dinheiro(imovel['preco_m2'])}")
            e.write(f"**Tipo:** {imovel['tipo_terreno'] or 'Não informado'}")
            f.write(f"**Aderência:** {'Sim' if imovel['aderencia_config'] else 'Não'}")
            if imovel["endereco"]:
                st.caption(f"Endereço: {imovel['endereco']}")
            if imovel["descricao"]:
                st.write(imovel["descricao"])
            if imovel["observacoes"]:
                st.caption(imovel["observacoes"])
            if imovel["url_anuncio"].startswith(("https://", "http://")):
                st.link_button("Abrir anúncio original", imovel["url_anuncio"])
            else:
                st.caption("Link original não disponível na base.")

with st.expander("Tabela completa dos resultados"):
    tabela = resultado.copy()
    colunas = ["fonte", "titulo", "municipio", "estado", "tipo_terreno", "area_m2", "area_hectares", "preco_brl", "preco_m2", "aderencia_config", "url_anuncio"]
    st.dataframe(tabela[colunas], use_container_width=True, hide_index=True)

st.divider()
st.caption("Radar Imobiliário | Base atualizada por importação de fontes | Confirme informações e condições diretamente no anúncio original.")
