import json
import requests
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Radar Imobiliário", page_icon="🏡", layout="wide")

CX_ID = "c5409b643755144a5"
IBGE_URL = "https://servicodados.ibge.gov.br/api/v1/localidades/estados"

ESTADOS = {
    "AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas",
    "BA": "Bahia", "CE": "Ceará", "DF": "Distrito Federal", "ES": "Espírito Santo",
    "GO": "Goiás", "MA": "Maranhão", "MT": "Mato Grosso", "MS": "Mato Grosso do Sul",
    "MG": "Minas Gerais", "PA": "Pará", "PB": "Paraíba", "PR": "Paraná",
    "PE": "Pernambuco", "PI": "Piauí", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte",
    "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima", "SC": "Santa Catarina",
    "SP": "São Paulo", "SE": "Sergipe", "TO": "Tocantins",
}

@st.cache_data(ttl=86400, show_spinner=False)
def carregar_municipios(uf):
    resposta = requests.get(f"{IBGE_URL}/{uf}/municipios", timeout=20)
    resposta.raise_for_status()
    return sorted(item["nome"] for item in resposta.json())

st.title("🏡 Radar Imobiliário")
st.caption("Busca de terrenos, glebas e áreas para oportunidades imobiliárias em diferentes regiões do Brasil.")
st.divider()
st.subheader("O que você está procurando?")

# Localização: selecionar o estado e escolher vários municípios em uma lista suspensa pesquisável.
col_local1, col_local2 = st.columns([1, 2])
with col_local1:
    estado = st.selectbox(
        "Estado",
        options=list(ESTADOS.keys()),
        format_func=lambda uf: f"{ESTADOS[uf]} ({uf})",
        key="estado_busca",
    )

try:
    lista_municipios = carregar_municipios(estado)
except requests.RequestException:
    lista_municipios = []
    st.error("Não foi possível carregar os municípios do IBGE. Verifique a conexão e tente novamente.")

with col_local2:
    if lista_municipios:
        municipios = st.multiselect(
            "Municípios",
            options=lista_municipios,
            placeholder="Digite para localizar e selecione um ou mais municípios",
            help="A lista contém os municípios oficiais do estado selecionado. Você pode pesquisar pelo nome e escolher vários.",
            key=f"municipios_{estado}",
        )
        st.caption(f"{len(municipios)} de {len(lista_municipios)} municípios selecionados")
    else:
        municipios = []
        st.multiselect(
            "Municípios",
            options=[],
            placeholder="Lista de municípios indisponível",
            disabled=True,
        )

st.divider()
with st.form("form_busca_web"):
    c1, c2, c3 = st.columns(3)
    with c1:
        tipo = st.selectbox(
            "Tipo de imóvel",
            ["Terreno", "Área industrial", "Área comercial", "Gleba", "Fazenda", "Área rural", "Galpão", "Outro"],
        )
        area_min = st.number_input("Área mínima (m²)", min_value=0, value=0, step=10000)
    with c2:
        area_max = st.number_input("Área máxima (m²; 0 = sem limite)", min_value=0, value=0, step=10000)
    with c3:
        preco_max = st.number_input("Preço máximo (R$; 0 = sem limite)", min_value=0, value=0, step=100000)

    caracteristicas = st.text_input(
        "Características desejadas",
        placeholder="Ex.: acesso rodoviário, zoneamento industrial, energia, água, topografia plana",
    )
    pesquisar = st.form_submit_button("Pesquisar anúncios", type="primary", use_container_width=True)

if pesquisar:
    if not municipios:
        st.warning("Selecione pelo menos um município antes de pesquisar.")
    else:
        termos = [tipo, "(" + " OR ".join(f'"{m}"' for m in municipios) + ")", estado]
        if area_min > 0:
            termos.append(f"área a partir de {area_min} m²")
        if area_max > 0:
            termos.append(f"área até {area_max} m²")
        if preco_max > 0:
            termos.append(f"preço até R$ {preco_max}")
        if caracteristicas.strip():
            termos.append(caracteristicas.strip())

        consulta = " ".join(termos)
        consulta_js = json.dumps(consulta, ensure_ascii=False).replace("</", "<\\/")
        html_busca = f"""
        <div id="radar-google-search"><div class="gcse-search" data-gname="radarSearch"></div></div>
        <script>
          window.__gcse = {{
            parsetags: 'onload',
            callback: function() {{
              try {{
                var elemento = google.search.cse.element.getElement('radarSearch');
                if (elemento) elemento.execute({consulta_js});
              }} catch (erro) {{
                document.getElementById('radar-google-search').innerText =
                  'A busca automática não foi iniciada. Digite os termos na caixa de pesquisa.';
              }}
            }}
          }};
        </script>
        <script async src="https://cse.google.com/cse.js?cx={CX_ID}"></script>
        """
        st.subheader("Resultados da pesquisa")
        components.html(html_busca, height=900, scrolling=True)
        st.caption("Os resultados são localizados pelo Google nos sites incluídos no mecanismo. Confirme área, preço e localização no anúncio original.")
else:
    st.info("Selecione o estado, escolha um ou mais municípios na lista suspensa e preencha os critérios para pesquisar.")

st.divider()
st.caption("Radar Imobiliário | Ferramenta de busca. A negociação e a validação das informações ocorrem diretamente com o anunciante.")
