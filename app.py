
import streamlit as st
from urllib.parse import urlencode

# =====================================================
# CONFIGURACAO
# =====================================================

st.set_page_config(
    page_title="Radar Imobiliario",
    page_icon="🏡",
    layout="wide"
)

# =====================================================
# IDENTIDADE
# =====================================================

st.title("🏡 Radar Imobiliario")
st.caption(
    "Buscador nacional de terrenos, glebas e propriedades "
    "para prospeccao imobiliaria."
)

st.divider()

# =====================================================
# FONTES DE PESQUISA
# =====================================================

FONTES = {
    "OLX": "olx.com.br",
    "Viva Real": "vivareal.com.br",
    "ZAP Imoveis": "zapimoveis.com.br",
    "Imovelweb": "imovelweb.com.br",
    "Chaves na Mao": "chavesnamao.com.br",
    "Mercado Livre": "mercadolivre.com.br",
    "MF Rural": "mfrural.com.br",
    "Chaozao": "chaozao.com.br"
}

ESTADOS = {
    "Todos": "",
    "Acre": "AC",
    "Alagoas": "AL",
    "Amapa": "AP",
    "Amazonas": "AM",
    "Bahia": "BA",
    "Ceara": "CE",
    "Distrito Federal": "DF",
    "Espirito Santo": "ES",
    "Goias": "GO",
    "Maranhao": "MA",
    "Mato Grosso": "MT",
    "Mato Grosso do Sul": "MS",
    "Minas Gerais": "MG",
    "Para": "PA",
    "Paraiba": "PB",
    "Parana": "PR",
    "Pernambuco": "PE",
    "Piaui": "PI",
    "Rio de Janeiro": "RJ",
    "Rio Grande do Norte": "RN",
    "Rio Grande do Sul": "RS",
    "Rondonia": "RO",
    "Roraima": "RR",
    "Santa Catarina": "SC",
    "Sao Paulo": "SP",
    "Sergipe": "SE",
    "Tocantins": "TO"
}

# =====================================================
# FORMULARIO DE PESQUISA
# =====================================================

st.header("Filtros de pesquisa")

col1, col2 = st.columns(2)

with col1:
    estado_nome = st.selectbox(
        "Estado",
        list(ESTADOS.keys())
    )

    municipio = st.text_input(
        "Municipio",
        placeholder="Ex.: Curitiba"
    )

    categoria = st.selectbox(
        "Tipo de propriedade",
        [
            "Terreno",
            "Area industrial",
            "Area comercial",
            "Gleba",
            "Area rural",
            "Fazenda",
            "Sitio",
            "Chacara",
            "Lote",
            "Area para empreendimento"
        ]
    )

with col2:
    palavras = st.text_input(
        "Palavras-chave adicionais",
        placeholder="Ex.: rodovia, industrial, acesso asfaltado"
    )

    anunciante = st.selectbox(
        "Tipo de anunciante",
        [
            "Todos",
            "Particular",
            "Imobiliaria ou corretor"
        ]
    )

    finalidade = st.selectbox(
        "Finalidade",
        ["Venda"]
    )

col3, col4 = st.columns(2)

with col3:
    area_min = st.number_input(
        "Area minima (m²)",
        min_value=0,
        value=0,
        step=1000
    )

    preco_min = st.number_input(
        "Preco minimo (R$)",
        min_value=0,
        value=0,
        step=10000
    )

with col4:
    area_max = st.number_input(
        "Area maxima (m²) — 0 = sem limite",
        min_value=0,
        value=0,
        step=1000
    )

    preco_max = st.number_input(
        "Preco maximo (R$) — 0 = sem limite",
        min_value=0,
        value=0,
        step=10000
    )

# =====================================================
# CONSTRUCAO DA PESQUISA
# =====================================================

def montar_consulta():
    termos = [categoria, "venda"]

    if municipio.strip():
        termos.append(municipio.strip())

    if estado_nome != "Todos":
        termos.append(estado_nome)
        termos.append(ESTADOS[estado_nome])

    if palavras.strip():
        termos.append(palavras.strip())

    if area_min > 0:
        termos.append(f"area acima de {area_min} metros quadrados")

    if area_max > 0:
        termos.append(f"area ate {area_max} metros quadrados")

    if preco_min > 0:
        termos.append(f"preco acima de {preco_min} reais")

    if preco_max > 0:
        termos.append(f"preco ate {preco_max} reais")

    if anunciante == "Particular":
        termos.append("proprietario particular")

    elif anunciante == "Imobiliaria ou corretor":
        termos.append("imobiliaria corretor")

    return " ".join(termos)


# =====================================================
# EXECUCAO
# =====================================================

st.divider()

pesquisar = st.button(
    "🔎 Pesquisar terrenos",
    type="primary",
    use_container_width=True
)

if pesquisar:

    consulta = montar_consulta()

    st.session_state["consulta"] = consulta

if "consulta" in st.session_state:

    consulta = st.session_state["consulta"]

    st.subheader("Resultados da pesquisa")

    st.write(f"**Criterios:** {consulta}")

    st.info(
        "Selecione uma fonte para abrir os anuncios "
        "correspondentes. Os resultados permanecem "
        "nos portais originais."
    )

    # Pesquisa geral em cada fonte pelo Google

    st.markdown("### Pesquisa por plataforma")

    colunas = st.columns(2)

    for indice, (nome, dominio) in enumerate(FONTES.items()):

        query = f"site:{dominio} {consulta}"

        url = (
            "https://www.google.com/search?"
            + urlencode({"q": query})
        )

        with colunas[indice % 2]:
            st.link_button(
                f"Pesquisar no {nome}",
                url,
                use_container_width=True
            )

    # Pesquisa geral sem restricao de dominio

    st.divider()

    st.markdown("### Busca ampliada")

    query_ampla = consulta + " terreno a venda Brasil"

    url_ampla = (
        "https://www.google.com/search?"
        + urlencode({"q": query_ampla})
    )

    st.link_button(
        "🌎 Pesquisar em toda a internet",
        url_ampla,
        use_container_width=True
    )

    # Link direto para categoria de terrenos na OLX

    st.divider()

    st.markdown("### Acesso direto aos portais")

    st.link_button(
        "Abrir terrenos na OLX",
        "https://www.olx.com.br/imoveis/terrenos/compra",
        use_container_width=True
    )

    st.link_button(
        "Abrir portal Viva Real",
        "https://www.vivareal.com.br/",
        use_container_width=True
    )

    st.link_button(
        "Abrir portal Imovelweb",
        "https://www.imovelweb.com.br/",
        use_container_width=True
    )

# =====================================================
# INFORMACOES
# =====================================================

st.divider()

with st.expander("Como funciona o Radar?"):

    st.write(
        """
        O Radar organiza os criterios de pesquisa e direciona
        o usuario para as plataformas imobiliarias originais.

        Os anuncios nao sao copiados nem armazenados
        automaticamente nesta versao.

        Os filtros de area e preco sao incorporados como
        termos de pesquisa. A aplicacao efetiva desses filtros
        depende dos recursos de cada portal.

        Sempre confira os valores, dimensoes e condicoes
        diretamente no anuncio original.
        """
    )

st.caption(
    "Radar Imobiliario | Inteligencia e prospeccao "
    "de terrenos | Versao de busca"
)
