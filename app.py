"""Painel local de exploração do conjunto US Accidents March 2023."""
import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from scripts.analise import COLUNAS, carregar_amostra, comparar_modelos

st.set_page_config(page_title="US Accidents — exploração", layout="wide")
st.title("Acidentes de trânsito nos EUA")
st.caption("Exploração demonstrativa em amostra reprodutível. Os resultados não representam métricas oficiais do conjunto completo.")

padrao = Path(__file__).with_name("US_Accidents_March23.csv")
caminho = Path(os.environ.get("US_ACCIDENTS_CSV", padrao))
if not caminho.is_file():
    st.error(f"CSV não encontrado em `{caminho}`. Obtenha o arquivo de origem e configure US_ACCIDENTS_CSV. O CSV não é fornecido nem enviado pelo aplicativo.")
    st.stop()

with st.sidebar:
    st.header("Amostragem")
    n = st.select_slider("Linhas na amostra", options=[5000, 10000, 25000, 50000], value=10000)
    seed = st.number_input("Semente", min_value=0, max_value=2**31 - 1, value=42)

@st.cache_data(show_spinner="Lendo o CSV em blocos e montando a amostra…")
def dados(path, tamanho, semente, mtime):
    return carregar_amostra(path, tamanho, semente)

try:
    df = dados(str(caminho), int(n), int(seed), caminho.stat().st_mtime)
except Exception as exc:
    st.error(f"Não foi possível ler o CSV: {exc}")
    st.stop()

st.info(f"Amostra: {len(df):,} linhas. A leitura percorre o arquivo completo; ausências e distribuição abaixo são estimativas da amostra.")
left, right = st.columns(2)
with left:
    freq = df["Severity"].value_counts(dropna=False).rename_axis("Severidade").reset_index(name="Linhas")
    st.plotly_chart(px.bar(freq, x="Severidade", y="Linhas", title="Distribuição da severidade", text_auto=True), use_container_width=True)
with right:
    miss = (df[COLUNAS].isna().mean().mul(100).sort_values(ascending=False).rename("Ausentes (%)").reset_index(names="Campo"))
    st.plotly_chart(px.bar(miss, x="Ausentes (%)", y="Campo", orientation="h", title="Ausências por campo (amostra)"), use_container_width=True)

st.subheader("Comparação de modelos")
st.caption("Validação estratificada dentro da amostra. Acurácia e F1 macro são métricas exploratórias; não implicam generalização para dados futuros ou outras regiões.")
if st.button("Ajustar e comparar modelos", type="primary"):
    with st.spinner("Ajustando modelos…"):
        try:
            resultados = comparar_modelos(df)
            st.plotly_chart(px.bar(resultados, x="Modelo", y="F1 macro", color="Modelo", title="F1 macro na validação estratificada", range_y=[0, 1]), use_container_width=True)
            st.dataframe(resultados, hide_index=True, use_container_width=True)
        except ValueError as exc:
            st.warning(str(exc))
st.caption("Dados permanecem no ambiente local. Para uma versão estática dos gráficos, execute `python scripts/gerar_relatorio.py`.")
