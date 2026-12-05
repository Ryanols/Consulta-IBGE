
import streamlit as st
import requests
import pandas as pd
import plotly.express as px

from datetime import datetime

# CONFIGURAÇÃO DA PÁGINA
st.set_page_config(
    page_title="ClimaNow",
    page_icon="🌤️",
    layout="wide"
)

# ESTILO VISUAL
st.markdown("""
<style>

.stApp {
    background: linear-gradient(135deg, #101c36, #1c3558);
    color: white;
}

h1, h2, h3, p, label {
    color: white !important;
}

.card {
    background-color: #263f63;
    padding: 25px;
    border-radius: 15px;
    text-align: center;
    border: 1px solid #456080;
}

.card h2 {
    font-size: 18px;
    color: #b9d5f5 !important;
}

.card h1 {
    font-size: 35px;
}

.dia {
    background-color: #263f63;
    padding: 18px;
    border-radius: 12px;
    text-align: center;
    border: 1px solid #456080;
    margin-bottom: 10px;
}

</style>
""", unsafe_allow_html=True)


# HISTÓRICO DE PESQUISAS
if "historico" not in st.session_state:
    st.session_state.historico = []


# CABEÇALHO
st.title("🌤️ ClimaNow")
st.write("Seu aplicativo de previsão do tempo.")
st.divider()


# API KEY
API_KEY = st.secrets["OPENWEATHER_API_KEY"]


# CAMPO DE PESQUISA
cidade = st.text_input(
    "📍 Digite sua cidade",
    placeholder="Exemplo: Belo Horizonte"
)


# SELECIONAR CIDADE DO HISTÓRICO
if st.session_state.historico:

    st.subheader("🕘 Histórico de pesquisas")

    cidade_historico = st.selectbox(
        "Escolha uma cidade pesquisada anteriormente:",
        ["Selecione uma cidade"] + st.session_state.historico
    )

    if cidade_historico != "Selecione uma cidade":

        if st.button("Pesquisar cidade do histórico"):
            st.session_state.cidade_selecionada = cidade_historico
            st.rerun()


# BOTÃO DE CONSULTA
consultar = st.button("Consultar previsão")

# RECUPERAR CIDADE DO HISTÓRICO
if "cidade_selecionada" in st.session_state:

    cidade = st.session_state.cidade_selecionada
    del st.session_state.cidade_selecionada
    consultar = True


if consultar:

    if cidade:

        parametros = {
            "q": cidade,
            "appid": API_KEY,
            "units": "metric",
            "lang": "pt_br"
        }

        try:

            # CONSULTAR CLIMA ATUAL
            url = "https://api.openweathermap.org/data/2.5/weather"

            resposta = requests.get(
                url,
                params=parametros,
                timeout=15
            )

            if resposta.status_code == 200:

                dados = resposta.json()

                # SALVAR NO HISTÓRICO
                cidade_encontrada = dados["name"]

                historico = st.session_state.historico

                if cidade_encontrada in historico:
                    historico.remove(cidade_encontrada)

                historico.insert(0, cidade_encontrada)

                st.session_state.historico = historico[:10]

                # INFORMAÇÕES ATUAIS
                temperatura = dados["main"]["temp"]
                sensacao = dados["main"]["feels_like"]
                umidade = dados["main"]["humidity"]
                descricao = dados["weather"][0]["description"]
                vento = dados["wind"]["speed"]
                pais = dados["sys"]["country"]

                st.success(
                    f"Clima encontrado para {cidade_encontrada}, {pais}!"
                )

                st.subheader("🌡️ Condições atuais")

                col1, col2, col3 = st.columns(3)

                with col1:
                    st.markdown(f"""
                    <div class="card">
                        <h2>Temperatura</h2>
                        <h1>{temperatura:.1f}°C</h1>
                    </div>
                    """, unsafe_allow_html=True)

                with col2:
                    st.markdown(f"""
                    <div class="card">
                        <h2>Sensação térmica</h2>
                        <h1>{sensacao:.1f}°C</h1>
                    </div>
                    """, unsafe_allow_html=True)

                with col3:
                    st.markdown(f"""
                    <div class="card">
                        <h2>Umidade</h2>
                        <h1>{umidade}%</h1>
                    </div>
                    """, unsafe_allow_html=True)

                st.write("")

                col4, col5 = st.columns(2)

                with col4:
                    st.info(
                        f"🌥️ Condição: {descricao.capitalize()}"
                    )

                with col5:
                    st.info(
                        f"💨 Velocidade do vento: {vento} m/s"
                    )


                # PREVISÃO DOS PRÓXIMOS CINCO DIAS
                st.divider()

                st.subheader("📅 Previsão para os próximos 5 dias")

                url_previsao = (
                    "https://api.openweathermap.org/data/2.5/forecast"
                )

                resposta_previsao = requests.get(
                    url_previsao,
                    params=parametros,
                    timeout=15
                )

                if resposta_previsao.status_code == 200:

                    previsao = resposta_previsao.json()

                    registros = []

                    for item in previsao["list"]:

                        data = datetime.strptime(
                            item["dt_txt"],
                            "%Y-%m-%d %H:%M:%S"
                        )

                        registros.append({
                            "Data": data,
                            "Temperatura": item["main"]["temp"],
                            "Minima": item["main"]["temp_min"],
                            "Maxima": item["main"]["temp_max"],
                            "Umidade": item["main"]["humidity"]
                        })

                    df = pd.DataFrame(registros)

                    df["Dia"] = df["Data"].dt.date

                    resumo = df.groupby("Dia").agg(
                        Minima=("Minima", "min"),
                        Maxima=("Maxima", "max"),
                        Temperatura=("Temperatura", "mean"),
                        Umidade=("Umidade", "mean")
                    ).reset_index()

                    for _, dia in resumo.head(5).iterrows():

                        data_formatada = dia["Dia"].strftime("%d/%m/%Y")

                        st.markdown(f"""
                        <div class="dia">
                            <h3>📅 {data_formatada}</h3>
                            <h2>{dia['Minima']:.1f}°C - {dia['Maxima']:.1f}°C</h2>
                            <p>🌡️ Temperatura média: {dia['Temperatura']:.1f}°C</p>
                            <p>💧 Umidade média: {dia['Umidade']:.0f}%</p>
                        </div>
                        """, unsafe_allow_html=True)


                    # GRÁFICO
                    st.divider()

                    st.subheader("📊 Gráfico de temperatura")

                    grafico = px.line(
                        resumo.head(5),
                        x="Dia",
                        y=["Minima", "Temperatura", "Maxima"],
                        markers=True,
                        template="plotly_dark",
                        title="Temperaturas previstas para os próximos dias",
                        labels={
                            "value": "Temperatura (°C)",
                            "variable": "Medição",
                            "Dia": "Data"
                        }
                    )

                    grafico.update_layout(
                        paper_bgcolor="#1c3558",
                        plot_bgcolor="#1c3558",
                        font_color="white"
                    )

                    st.plotly_chart(
                        grafico,
                        use_container_width=True
                    )

                else:

                    st.error("Erro ao consultar a previsão!")

                    st.write(
                        resposta_previsao.json().get(
                            "message",
                            "Erro desconhecido"
                        )
                    )

            else:

                st.error("Erro ao consultar o clima!")

                st.write("Código:", resposta.status_code)

                st.write(
                    resposta.json().get(
                        "message",
                        "Erro desconhecido"
                    )
                )

        except requests.exceptions.RequestException as erro:

            st.error(f"Erro de conexão: {erro}")

    else:

        st.warning("Digite o nome de uma cidade.")


# BOTÃO PARA LIMPAR HISTÓRICO
st.divider()

if st.session_state.historico:

    st.subheader("🗑️ Gerenciar histórico")

    if st.button("Limpar histórico"):
        st.session_state.historico = []
        st.rerun()


# RODAPÉ
st.divider()

st.caption(
    "ClimaNow | Dados meteorológicos fornecidos pela OpenWeather"
)
