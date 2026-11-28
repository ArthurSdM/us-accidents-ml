"""Gera tabelas e gráficos a partir dos resultados recebidos do Colab."""

try:
    from .aggregate_colab_results import main
except ImportError:
    from aggregate_colab_results import main


if __name__ == "__main__":
    raise SystemExit(main())
