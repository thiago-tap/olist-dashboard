"""
Testes unitários para o módulo src/rfm.py.

Coberturas:
- build_rfm() retorna dict com todas as chaves esperadas e HTML não vazio
- _atribuir_labels_clusters() mapeia corretamente clusters a segmentos:
    o cluster com menor recência + maior monetário → "Champions"
- Os 4 segmentos (Champions, Loyal, At Risk, Lost) aparecem nos dados
- Insights contêm ao menos 1 item com estrutura correta
"""

import pandas as pd
import pytest

from src.rfm import _atribuir_labels_clusters, build_rfm


def test_build_rfm_retorna_chaves_corretas(mock_bundle):
    """build_rfm() deve retornar dict com scatter_html, bar_html, summary_html e insights."""
    resultado = build_rfm(mock_bundle)

    assert "scatter_html" in resultado
    assert "bar_html" in resultado
    assert "summary_html" in resultado
    assert "insights" in resultado


def test_graficos_rfm_retornam_html(mock_bundle):
    """Os 3 gráficos RFM devem retornar HTML Plotly válido."""
    resultado = build_rfm(mock_bundle)

    for chave in ["scatter_html", "bar_html", "summary_html"]:
        html = resultado[chave]
        assert isinstance(html, str) and len(html) > 100, \
            f"'{chave}' parece vazio ou muito curto"


def test_atribuir_labels_champions():
    """
    _atribuir_labels_clusters() deve rotular como 'Champions' o cluster
    com menor recência e maior monetário.

    Cria 4 clusters com perfis claros e verifica que o scoring
    (menor recência + maior frequência + maior monetário) identifica
    corretamente o melhor cluster como 'Champions'.
    """
    rfm = pd.DataFrame({
        "customer_unique_id": [f"c{i}" for i in range(8)],
        # Cluster 0: recência baixa, frequência alta, monetário alto → Champions
        "Recency":   [  5,   7, 300, 320, 180, 200, 400, 410],
        "Frequency": [ 10,   9,   3,   2,   5,   4,   1,   1],
        "Monetary":  [500, 450, 150, 120, 250, 230,  60,  50],
        "Cluster":   [  0,   0,   1,   1,   2,   2,   3,   3],
    })

    rfm_rotulado = _atribuir_labels_clusters(rfm.copy())

    assert "Segment" in rfm_rotulado.columns
    # O cluster 0 (menor recência, maior monetário) deve ser "Champions"
    segmento_cluster0 = rfm_rotulado[rfm_rotulado["Cluster"] == 0]["Segment"].iloc[0]
    assert segmento_cluster0 == "Champions", (
        f"Cluster 0 deveria ser 'Champions', mas foi '{segmento_cluster0}'"
    )

    # O cluster 3 (maior recência, menor monetário) deve ser "Lost"
    segmento_cluster3 = rfm_rotulado[rfm_rotulado["Cluster"] == 3]["Segment"].iloc[0]
    assert segmento_cluster3 == "Lost", (
        f"Cluster 3 deveria ser 'Lost', mas foi '{segmento_cluster3}'"
    )


def test_todos_segmentos_presentes(mock_bundle):
    """
    Com 4 clientes de perfis bem distintos no mock, o K-Means deve gerar
    4 segmentos. Verificamos que os 4 rótulos estão presentes nos dados.
    """
    resultado = build_rfm(mock_bundle)
    # Se os segmentos estão no HTML da tabela, estão presentes
    summary_html = resultado["summary_html"]
    for segmento in ["Champions", "Loyal", "At Risk", "Lost"]:
        assert segmento in summary_html, \
            f"Segmento '{segmento}' não encontrado na tabela resumo"


def test_insights_rfm_tem_estrutura_correta(mock_bundle):
    """Insights RFM devem ser lista de dicts com icon, label, value, color."""
    insights = build_rfm(mock_bundle)["insights"]

    assert isinstance(insights, list)
    assert len(insights) >= 1

    for i, ins in enumerate(insights):
        for chave in ["icon", "label", "value", "color"]:
            assert chave in ins, f"Insight {i} sem chave '{chave}'"
