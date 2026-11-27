"""Funções comuns ao painel e à geração do relatório estático."""
import csv
import random

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.ensemble import RandomForestClassifier

COLUNAS = ["Severity", "Start_Time", "Start_Lat", "Start_Lng", "Distance(mi)", "Temperature(F)", "Humidity(%)", "Weather_Condition", "State", "Sunrise_Sunset"]


def carregar_amostra(caminho, tamanho=10000, semente=42, bloco=50000):
    """Reservoir sampling por linhas: amostra sem viés de posição, em uma passagem."""
    rng = random.Random(int(semente))
    reservatorio = []
    total = 0
    with open(caminho, newline="", encoding="utf-8-sig") as arquivo:
        leitor = csv.DictReader(arquivo)
        faltantes = set(COLUNAS) - set(leitor.fieldnames or [])
        if faltantes:
            raise ValueError(f"Colunas esperadas não encontradas: {', '.join(sorted(faltantes))}")
        for linha in leitor:
            total += 1
            item = {c: linha.get(c) or None for c in COLUNAS}
            if len(reservatorio) < tamanho:
                reservatorio.append(item)
            else:
                pos = rng.randrange(total)
                if pos < tamanho:
                    reservatorio[pos] = item
    if total == 0:
        raise ValueError("O CSV não contém linhas.")
    df = pd.DataFrame(reservatorio)
    for c in ["Severity", "Start_Lat", "Start_Lng", "Distance(mi)", "Temperature(F)", "Humidity(%)"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def comparar_modelos(df):
    dados = df.dropna(subset=["Severity"]).copy()
    dados["Severity"] = dados["Severity"].astype(int).astype(str)
    # Ignorar classes com menos de dois casos para permitir a divisão estratificada.
    counts = dados["Severity"].value_counts()
    dados = dados[dados["Severity"].isin(counts[counts >= 2].index)]
    if dados["Severity"].nunique() < 2 or len(dados) < 20:
        raise ValueError("A amostra não tem linhas/classes suficientes para comparar modelos.")
    features = ["Start_Lat", "Start_Lng", "Distance(mi)", "Temperature(F)", "Humidity(%)", "Weather_Condition", "State", "Sunrise_Sunset"]
    X, y = dados[features], dados["Severity"]
    num = ["Start_Lat", "Start_Lng", "Distance(mi)", "Temperature(F)", "Humidity(%)"]
    cat = ["Weather_Condition", "State", "Sunrise_Sunset"]
    pre = ColumnTransformer([
        ("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), num),
        ("cat", make_pipeline(SimpleImputer(strategy="most_frequent"), OneHotEncoder(handle_unknown="ignore", min_frequency=10)), cat),
    ])
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=.25, random_state=42, stratify=y)
    modelos = [
        ("Regressão logística", LogisticRegression(max_iter=500, class_weight="balanced")),
        ("Floresta aleatória", RandomForestClassifier(n_estimators=100, min_samples_leaf=2, class_weight="balanced_subsample", n_jobs=-1, random_state=42)),
    ]
    resultados = []
    for nome, modelo in modelos:
        pipe = make_pipeline(pre, modelo)
        pipe.fit(Xtr, ytr)
        pred = pipe.predict(Xte)
        resultados.append({"Modelo": nome, "Acurácia": accuracy_score(yte, pred), "F1 macro": f1_score(yte, pred, average="macro", zero_division=0), "Linhas treino": len(Xtr), "Linhas validação": len(Xte)})
    return pd.DataFrame(resultados).sort_values("F1 macro", ascending=False)
