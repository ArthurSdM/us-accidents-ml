"""Gera gráficos estáticos agregados; nenhum registro individual é exportado."""
import argparse
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from analise import COLUNAS, carregar_amostra, comparar_modelos

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arquivo", default=os.environ.get("US_ACCIDENTS_CSV", "US_Accidents_March23.csv"))
    parser.add_argument("--saida", default="outputs")
    parser.add_argument("--amostra", type=int, default=50000)
    parser.add_argument("--semente", type=int, default=42)
    args = parser.parse_args()
    out = Path(args.saida); out.mkdir(parents=True, exist_ok=True)
    df = carregar_amostra(args.arquivo, args.amostra, args.semente)
    counts = df["Severity"].value_counts(dropna=False).sort_index()
    ax = counts.plot.bar(color="#3569a8", title="Distribuição da severidade (amostra)")
    ax.set_xlabel("Severity"); ax.set_ylabel("Linhas amostradas"); plt.tight_layout()
    plt.savefig(out / "distribuicao_severidade.png", dpi=160); plt.close()
    aus = df[COLUNAS].isna().mean().mul(100).sort_values()
    ax = aus.plot.barh(color="#c66b3d", title="Campos ausentes (%) na amostra")
    ax.set_xlabel("Ausentes (%)"); plt.tight_layout()
    plt.savefig(out / "ausencias.png", dpi=160); plt.close()
    res = comparar_modelos(df)
    ax = res.set_index("Modelo")["F1 macro"].plot.bar(color="#4a8c72", ylim=(0, 1), title="Comparação exploratória — F1 macro")
    ax.set_ylabel("F1 macro"); plt.tight_layout()
    plt.savefig(out / "comparacao_modelos.png", dpi=160); plt.close()
    res.to_csv(out / "metricas_modelos.csv", index=False)
    print(f"Gráficos agregados e métricas salvos em {out.resolve()}; amostra={len(df)}, semente={args.semente}.")

if __name__ == "__main__":
    main()
