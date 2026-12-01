"""Painel de comparação dos modelos treinados pelos integrantes."""

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from scripts.colab_results import load_result_files, summarize_results


ROOT = Path(__file__).resolve().parent
RESULTS_DIR = ROOT / "colab_results"
CONTRACT_PATH = ROOT / "prepared" / "modeling_contract.json"

st.set_page_config(page_title="US Accidents — comparação de modelos", layout="wide")
st.title("Comparação de modelos — US Accidents")
st.caption(
    "Os modelos são comparados a partir dos JSONs exportados pelo Colab ou de execuções locais. "
    "Este painel apenas lê e agrega resultados compatíveis; não treina modelos."
)

try:
    rejected_results: list[dict[str, str]] = []
    results = load_result_files(RESULTS_DIR, rejected=rejected_results)
    summary_rows, fold_rows = summarize_results(results)
except (OSError, ValueError, json.JSONDecodeError) as exc:
    st.error(f"Não consegui carregar os resultados: {exc}", icon=":material/error:")
    st.stop()

if rejected_results:
    with st.expander("Ver JSONs que ficaram fora"):
        st.warning(
            "Os arquivos abaixo têm outro esquema, contrato ou partições do protocolo principal e foram "
            "ignorados para não misturar experimentos diferentes.",
            title="Resultados incompatíveis",
        )
        st.dataframe(
            pd.DataFrame(rejected_results),
            hide_index=True,
            alt="JSONs ignorados e motivo",
        )

if not results:
    st.info(
        "Ainda não há resultados compatíveis. Coloque JSONs que sigam o mesmo esquema, contrato e protocolo em "
        f"`{RESULTS_DIR}` para montar a comparação.",
        title="Aguardando resultados do grupo",
    )
    st.markdown(
        "1. Cada integrante executa o modelo no Colab ou localmente, com o protocolo comum.\n"
        "2. Devolve um JSON com as validações de 2019, 2020 e 2021.\n"
        "3. Coloca esse JSON em `colab_results/`."
    )
    st.stop()

summary = pd.DataFrame(summary_rows)
folds = pd.DataFrame(fold_rows)
winner = summary.iloc[0]

if len(summary) == 1:
    st.info(
        "Há somente um JSON compatível. O painel pode mostrar esse resultado, mas ainda faltam arquivos para comparar diferentes modelos.",
        title="Comparação entre modelos pendente",
    )
platforms = sorted(summary["execution_platform"].dropna().unique())
if len(platforms) > 1:
    st.info(
        "Os resultados usam ambientes diferentes (" + ", ".join(platforms) + "). As métricas usam as mesmas partições, "
        "mas tempo e memória são observações do hardware de cada execução e não devem ser tratados como um benchmark controlado.",
        title="Execuções em ambientes diferentes",
    )

with st.container(horizontal=True):
    st.metric("Melhor F1 macro médio", f"{winner['macro_f1_mean']:.3f}", border=True)
    st.metric("Modelo na liderança", str(winner["model"]), border=True)
    st.metric("Modelos recebidos", str(len(summary)), border=True)

st.subheader("Desempenho nas validações temporais")
st.caption(
    "O F1 macro médio resume as validações de 2019, 2020 e 2021. O teste final de 2022 a março de 2023 "
    "permanece reservado até a escolha do modelo."
)
st.bar_chart(
    summary.sort_values("macro_f1_mean", ascending=False),
    x="model", y="macro_f1_mean",
    x_label="Modelo", y_label="F1 macro médio", alt="F1 macro médio por modelo nas validações temporais",
)
st.line_chart(
    folds.sort_values("validation_year"),
    x="validation_year", y="macro_f1", color="model",
    x_label="Ano de validação", y_label="F1 macro", alt="F1 macro de cada modelo em 2019, 2020 e 2021",
)

st.subheader("Resumo das métricas")
display_columns = [
    "model", "execution_platform", "macro_f1_mean", "macro_f1_std", "balanced_accuracy_mean", "accuracy_mean",
    "recall_class_1_mean", "recall_class_2_mean", "recall_class_3_mean", "recall_class_4_mean",
    "fit_seconds_mean", "predict_seconds_mean", "peak_rss_mb_mean", "peak_rss_mb_max",
]
st.dataframe(
    summary[display_columns].rename(columns={
        "model": "Modelo", "execution_platform": "Ambiente", "macro_f1_mean": "F1 macro médio", "macro_f1_std": "Variação entre anos",
        "balanced_accuracy_mean": "Acurácia balanceada média", "accuracy_mean": "Acurácia média",
        "recall_class_1_mean": "Recall classe 1", "recall_class_2_mean": "Recall classe 2",
        "recall_class_3_mean": "Recall classe 3", "recall_class_4_mean": "Recall classe 4",
        "fit_seconds_mean": "Treino médio (s)", "predict_seconds_mean": "Previsão média (s)",
        "peak_rss_mb_mean": "Pico de memória médio (MB)", "peak_rss_mb_max": "Maior pico reportado (MB)",
    }).round(4), hide_index=True, alt="Métricas médias dos modelos recebidos do Colab ou de execuções locais",
)

model_name = st.selectbox("Ver detalhes de um modelo", options=summary["model"].tolist())
model_folds = folds[folds["model"] == model_name].sort_values("validation_year")
fold_name = st.selectbox("Ano de validação", options=model_folds["fold"].tolist())
selected_fold = next(
    fold for result in results if result["model_name"] == model_name
    for fold in result["fold_results"] if fold["name"] == fold_name
)
class_labels = ["1", "2", "3", "4"]
confusion = pd.DataFrame(
    selected_fold["metrics"]["confusion_matrix"],
    index=[f"Real {label}" for label in class_labels],
    columns=[f"Previsto {label}" for label in class_labels],
)
st.subheader(f"Matriz de confusão — {model_name}, {selected_fold['validation_year']}")
st.dataframe(confusion, alt="Matriz de confusão do modelo e ano selecionados")

class_metrics = pd.DataFrame.from_dict(
    selected_fold["metrics"]["per_class"], orient="index"
).rename_axis("Classe").reset_index()
st.subheader(f"Métricas por classe — {model_name}, {selected_fold['validation_year']}")
st.dataframe(
    class_metrics.rename(columns={
        "precision": "Precisão", "recall": "Recall", "f1": "F1", "support": "Suporte",
    }).round(4),
    hide_index=True,
    alt="Precisão, recall, F1 e suporte por classe no ano de validação selecionado",
)

if CONTRACT_PATH.is_file():
    contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
    with st.expander("Ver contrato usado nos notebooks"):
        st.write(f"Versão do contrato: {contract['contract_version']}")
        st.write(f"Alvo: `{contract['target']}`")
        st.write("Colunas de entrada:")
        st.code(", ".join(contract["feature_columns"]))
        st.write("Registros: sem amostragem; a métrica principal é F1 macro.")

st.caption("Compare também os resultados separados por ano: uma média alta pode esconder quedas em um período específico.")
