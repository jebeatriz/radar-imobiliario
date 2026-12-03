import json
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Radar Imobiliário",
    page_icon="🏡",
    layout="wide",
)

CX_ID = "c5409b643755144a5"

st.title("🏡 Radar Imobiliário")
st.caption("Busca de terrenos, glebas e áreas para oportunidades imobiliárias em diferentes regiões do Brasil.")
st.divider()

st.subheader("O que você está procurando?")

with st.form("form_busca_web"):
    c1, c2, c3 = st.columns(3)

    with c1:
        tipo = st.selectbox(
            "Tipo de imóvel",
            ["Terreno", "Área industrial", "Área comercial", "Gleba", "Fazenda", "Área rural", "Galpão", "Outro"],
        )
        municipios = st.multiselect(
            "Municípios",
            options=[],
            accept_new_options=True,
            placeholder="Digite um município e pressione Enter. Você pode adicionar vários.",
            help="Adicione quantos municípios quiser; cada um será incluído na mesma pesquisa.",
        )

    with c2:
        estado = st.selectbox(
            "Estado",
            ["Qualquer", "PR", "SC", "RS", "SP", "MG", "GO", "MT", "MS", "BA", "PE", "Outro"],
        )
        area_min = st.number_input("Área mínima (m²)", min_value=0, value=0, step=10000)

    with c3:
        area_max = st.number_input("Área máxima (m²; 0 = sem limite)", min_value=0, value=0, step=10000)
        preco_max = st.number_input("Preço máximo (R$; 0 = sem limite)", min_value=0, value=0, step=100000)

    caracteristicas = st.text_input(
        "Características desejadas",
        placeholder="Ex.: acesso rodoviário, zoneamento industrial, energia, água, topografia plana",
    )

    pesquisar = st.form_submit_button("Pesquisar anúncios", type="primary", use_container_width=True)

if pesquisar:
    termos = [tipo]

    municipios_limpos = [m.strip() for m in municipios if str(m).strip()]
    if len(municipios_limpos) == 1:
        termos.append(f'"{municipios_limpos[0]}"')
    elif municipios_limpos:
        termos.append("(" + " OR ".join(f'"{m}"' for m in municipios_limpos) + ")")

    if estado != "Qualquer":
        termos.append(estado)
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
    <div id="radar-google-search">
      <div class="gcse-search" data-gname="radarSearch"></div>
    </div>
    <script>
      window.__gcse = {{
        parsetags: 'onload',
        callback: function() {{
          try {{
            var elemento = google.search.cse.element.getElement('radarSearch');
            if (elemento) elemento.execute({consulta_js});
          }} catch (erro) {{
            document.getElementById('radar-google-search').innerText =
              'A busca automática não foi iniciada. Você pode digitar os termos diretamente na caixa de pesquisa.';
          }}
        }}
      }};
    </script>
    <script async src="https://cse.google.com/cse.js?cx={CX_ID}"></script>
    """

    st.subheader("Resultados da pesquisa")
    components.html(html_busca, height=900, scrolling=True)
    st.caption(
        "Os resultados são localizados pelo Google nos sites incluídos no mecanismo de pesquisa. "
        "Área, preço e demais características devem ser confirmados no anúncio original."
    )
else:
    st.info(
        "Preencha os critérios acima e clique em **Pesquisar anúncios**. "
        "Os resultados aparecerão aqui, com acesso às páginas das imobiliárias e portais de origem."
    )

st.divider()
st.caption("Radar Imobiliário | Ferramenta de busca. A negociação e a validação das informações ocorrem diretamente com o anunciante.")
