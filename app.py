
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from urllib.parse import quote

# ==========================================
# 1. CONFIGURAÇÃO DA PÁGINA
# ==========================================

st.set_page_config(
    page_title="Nomes do Brasil",
    page_icon="🇧🇷",
    layout="wide"
)

URL_NOMES = "https://servicodados.ibge.gov.br/api/v2/censos/nomes"
URL_ESTADOS = "https://servicodados.ibge.gov.br/api/v1/localidades/estados"


# ==========================================
# 2. CONEXÃO COM A API DO IBGE
# ==========================================

@st.cache_data(ttl=3600)
def fazer_requisicao(url, parametros=None):

    resposta = requests.get(
        url,
        params=parametros,
        timeout=20
    )

    resposta.raise_for_status()

    return resposta.json()


# ==========================================
# 3. CONSULTAR FREQUÊNCIA DO NOME
# ==========================================

@st.cache_data(ttl=3600)
def consultar_nome(nome):

    nome_formatado = quote(nome.strip(), safe="")

    url = f"{URL_NOMES}/{nome_formatado}"

    dados = fazer_requisicao(url)

    if not isinstance(dados, list) or len(dados) == 0:
        return []

    return dados[0].get("res", [])


# ==========================================
# 4. CONSULTAR DISTRIBUIÇÃO POR ESTADO
# ==========================================

@st.cache_data(ttl=3600)
def consultar_nome_por_estado(nome):

    nome_formatado = quote(nome.strip(), safe="")

    url = f"{URL_NOMES}/{nome_formatado}"

    dados = fazer_requisicao(
        url,
        parametros={"groupBy": "uf"}
    )

    return dados


# ==========================================
# 5. CONSULTAR NOMES DOS ESTADOS
# ==========================================

@st.cache_data(ttl=86400)
def consultar_estados():

    dados = fazer_requisicao(URL_ESTADOS)

    return {
        str(estado["id"]): estado["nome"]
        for estado in dados
    }


# ==========================================
# 6. ORGANIZAR DADOS POR DÉCADA
# ==========================================

def organizar_decadas(dados):

    if not dados:
        return pd.DataFrame()

    df = pd.DataFrame(dados)

    df["frequencia"] = pd.to_numeric(
        df["frequencia"],
        errors="coerce"
    )

    df = df.dropna(subset=["frequencia"])

    return df


# ==========================================
# 7. ORGANIZAR DADOS POR ESTADO
# ==========================================

def organizar_estados(dados):

    if not dados:
        return pd.DataFrame()

    nomes_estados = consultar_estados()

    resultados = []

    # Cada item representa um estado.
    for item in dados:

        codigo = str(item.get("localidade", ""))

        if not codigo or codigo == "BR":
            continue

        # Soma a frequência de todas as décadas daquele estado.
        periodos = item.get("res", [])

        total = sum(
            int(periodo.get("frequencia", 0))
            for periodo in periodos
        )

        nome_estado = nomes_estados.get(codigo)

        if nome_estado is not None:

            resultados.append({
                "Estado": nome_estado,
                "Frequência": total
            })

    df = pd.DataFrame(resultados)

    if not df.empty:

        df = df.sort_values(
            by="Frequência",
            ascending=False
        )

    return df


# ==========================================
# 8. COMPARAR DOIS NOMES
# ==========================================

def comparar_nomes(nome1, nome2):

    dados1 = consultar_nome(nome1)
    dados2 = consultar_nome(nome2)

    df1 = organizar_decadas(dados1)
    df2 = organizar_decadas(dados2)

    if df1.empty or df2.empty:
        return pd.DataFrame()

    total1 = int(df1["frequencia"].sum())
    total2 = int(df2["frequencia"].sum())

    return pd.DataFrame({
        "Nome": [
            nome1.title(),
            nome2.title()
        ],
        "Frequência": [
            total1,
            total2
        ]
    })


# ==========================================
# 9. TÍTULO E APRESENTAÇÃO
# ==========================================

st.title("🇧🇷 Nomes do Brasil")

st.subheader(
    "Descubra a popularidade dos nomes brasileiros"
)

st.write(
    "Pesquise nomes, consulte sua frequência histórica "
    "e descubra como eles estão distribuídos pelo Brasil."
)

st.caption(
    "Fonte: Instituto Brasileiro de Geografia e Estatística (IBGE). "
    "Dados baseados no Censo Demográfico de 2010."
)

st.divider()


# ==========================================
# 10. ABAS DO APLICATIVO
# ==========================================

aba1, aba2 = st.tabs([
    "🔎 Pesquisar nome",
    "⚖️ Comparar nomes"
])


# ==========================================
# 11. ABA DE PESQUISA INDIVIDUAL
# ==========================================

with aba1:

    st.header("Pesquisa de nomes")

    nome = st.text_input(
        "Digite o nome desejado:",
        placeholder="Exemplo: Maria",
        key="nome_individual"
    )

    pesquisar = st.button(
        "Pesquisar nome",
        type="primary",
        key="pesquisar_individual"
    )

    if pesquisar:

        if not nome.strip():

            st.warning("Digite um nome para pesquisar.")

        else:

            try:

                with st.spinner("Consultando o IBGE..."):

                    dados = consultar_nome(nome)

                df = organizar_decadas(dados)

                if df.empty:

                    st.warning(
                        "O IBGE não encontrou registros para esse nome."
                    )

                else:

                    total = int(df["frequencia"].sum())

                    st.success(
                        f"Resultados encontrados para {nome.title()}!"
                    )

                    # Indicadores
                    col1, col2 = st.columns(2)

                    with col1:

                        st.metric(
                            "Frequência acumulada",
                            f"{total:,}".replace(",", ".")
                        )

                    with col2:

                        st.metric(
                            "Períodos encontrados",
                            len(df)
                        )

                    st.caption(
                        "A frequência acumulada corresponde à soma "
                        "das frequências dos períodos retornados pelo IBGE."
                    )

                    st.divider()

                    # Gráfico por década
                    st.subheader("📊 Popularidade por década")

                    grafico = px.bar(
                        df,
                        x="periodo",
                        y="frequencia",
                        title=f"Popularidade do nome {nome.title()}",
                        labels={
                            "periodo": "Década",
                            "frequencia": "Quantidade de registros"
                        },
                        text_auto=True
                    )

                    st.plotly_chart(
                        grafico,
                        use_container_width=True
                    )

                    st.divider()

                    # Distribuição geográfica
                    st.subheader("🗺️ Distribuição por estado")

                    try:

                        with st.spinner(
                            "Consultando distribuição geográfica..."
                        ):

                            dados_geo = consultar_nome_por_estado(nome)

                            df_geo = organizar_estados(dados_geo)

                        if not df_geo.empty:

                            # Gráfico geográfico por estado
                            grafico_geo = px.bar(
                                df_geo,
                                x="Estado",
                                y="Frequência",
                                title="Frequência do nome por estado",
                                labels={
                                    "Estado": "Estado",
                                    "Frequência": "Quantidade de registros"
                                },
                                text_auto=True
                            )

                            grafico_geo.update_layout(
                                xaxis_tickangle=-45
                            )

                            st.plotly_chart(
                                grafico_geo,
                                use_container_width=True
                            )

                            # Tabela de estados
                            st.subheader("Tabela de frequência por estado")

                            st.dataframe(
                                df_geo,
                                use_container_width=True,
                                hide_index=True
                            )

                        else:

                            st.info(
                                "A API não retornou dados de frequência por estado."
                            )

                    except requests.exceptions.RequestException:

                        st.error(
                            "Não foi possível consultar os dados geográficos."
                        )

            except requests.exceptions.Timeout:

                st.error("A conexão com o IBGE demorou demais.")

            except requests.exceptions.ConnectionError:

                st.error("Não foi possível conectar à API do IBGE.")

            except requests.exceptions.HTTPError:

                st.error("A API do IBGE retornou um erro.")

            except (ValueError, KeyError, TypeError):

                st.error(
                    "Não foi possível interpretar os dados recebidos do IBGE."
                )

            except Exception as erro:

                st.error(f"Ocorreu um erro inesperado: {erro}")


# ==========================================
# 12. ABA DE COMPARAÇÃO
# ==========================================

with aba2:

    st.header("Comparação de nomes")

    st.write(
        "Compare a frequência histórica de dois nomes brasileiros."
    )

    col1, col2 = st.columns(2)

    with col1:

        nome1 = st.text_input(
            "Primeiro nome:",
            placeholder="Exemplo: Maria"
        )

    with col2:

        nome2 = st.text_input(
            "Segundo nome:",
            placeholder="Exemplo: Ana"
        )

    if st.button(
        "Comparar nomes",
        type="primary"
    ):

        if not nome1.strip() or not nome2.strip():

            st.warning("Preencha os dois campos.")

        elif nome1.strip().casefold() == nome2.strip().casefold():

            st.warning("Digite dois nomes diferentes.")

        else:

            try:

                with st.spinner("Comparando os nomes..."):

                    df_comparacao = comparar_nomes(
                        nome1.strip(),
                        nome2.strip()
                    )

                if df_comparacao.empty:

                    st.warning(
                        "Não foram encontrados registros para os dois nomes."
                    )

                else:

                    st.success("Comparação realizada com sucesso!")

                    # Exibir resultados
                    st.dataframe(
                        df_comparacao,
                        use_container_width=True,
                        hide_index=True
                    )

                    # Gráfico comparativo
                    grafico_comparacao = px.bar(
                        df_comparacao,
                        x="Nome",
                        y="Frequência",
                        color="Nome",
                        title="Comparação da frequência dos nomes",
                        text_auto=True
                    )

                    st.plotly_chart(
                        grafico_comparacao,
                        use_container_width=True
                    )

                    # Identificar o nome mais frequente
                    vencedor = df_comparacao.loc[
                        df_comparacao["Frequência"].idxmax()
                    ]

                    st.info(
                        f"O nome {vencedor['Nome']} possui "
                        f"a maior frequência acumulada entre os dois."
                    )

            except requests.exceptions.Timeout:

                st.error("A consulta demorou demais.")

            except requests.exceptions.ConnectionError:

                st.error("Não foi possível conectar ao IBGE.")

            except requests.exceptions.RequestException:

                st.error("Ocorreu um erro na consulta à API.")

            except Exception as erro:

                st.error(f"Erro inesperado: {erro}")


# ==========================================
# 13. RODAPÉ
# ==========================================

st.divider()

st.caption(
    "Desenvolvido em Python e Streamlit | "
    "Dados obtidos por meio da API oficial do IBGE."
)

st.caption(
    "Projeto acadêmico — Análise da Popularidade de Nomes no Brasil."
)
