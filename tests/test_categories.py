"""
Testes unitários para o módulo src/categories.py.

Coberturas:
- build_categories() retorna dict com as 4 chaves de gráfico + insights
- Todos os gráficos retornam HTML Plotly válido
- O ranking de categorias tem no máximo 15 linhas
- Insights têm estrutura correta com as chaves obrigatórias
"""

import pytest

from src.categories import _top15_categorias, build_categories


def test_build_categories_retorna_chaves_corretas(mock_bundle):
    """build_categories() deve retornar as 4 chaves de gráfico e insights."""
    resultado = build_categories(mock_bundle)

    assert "top_categories_html" in resultado
    assert "delivery_box_html" in resultado
    assert "review_dist_html" in resultado
    assert "monthly_category_html" in resultado
    assert "insights" in resultado


def test_graficos_categories_retornam_html(mock_bundle):
    """Os 4 gráficos de categorias devem retornar HTML Plotly válido."""
    resultado = build_categories(mock_bundle)

    for chave in [
        "top_categories_html", "delivery_box_html",
        "review_dist_html", "monthly_category_html",
    ]:
        html = resultado[chave]
        assert isinstance(html, str) and len(html) > 100, \
            f"'{chave}' parece vazio ou muito curto"


def test_top15_maximo_quinze_categorias(mock_bundle):
    """
    _top15_categorias() deve retornar no máximo 15 linhas,
    mesmo quando o dataset tem mais categorias.
    """
    import pandas as pd

    # Cria um DataFrame com 20 categorias distintas
    df_20_cats = mock_bundle.items[
        ["order_id", "product_category_name_english"]
    ].merge(
        mock_bundle.master[
            mock_bundle.master["order_status"] == "delivered"
        ][["order_id", "payment_value", "review_score"]],
        on="order_id",
        how="inner",
    ).copy()

    # Substitui categorias por 20 valores distintos
    cats_20 = [f"categoria_{i:02d}" for i in range(20)]
    df_20_cats["product_category_name_english"] = (
        df_20_cats["product_category_name_english"]
        .map({v: cats_20[i % 20] for i, v in enumerate(df_20_cats["product_category_name_english"].unique())})
    )

    top = _top15_categorias(df_20_cats)
    assert len(top) <= 15, f"Top categorias deveria ter ≤ 15 linhas, mas tem {len(top)}"


def test_insights_categories_tem_estrutura_correta(mock_bundle):
    """Insights de categorias devem ser lista de dicts com icon, label, value, color."""
    insights = build_categories(mock_bundle)["insights"]

    assert isinstance(insights, list)
    assert len(insights) >= 1

    for i, ins in enumerate(insights):
        for chave in ["icon", "label", "value", "color"]:
            assert chave in ins, f"Insight {i} sem chave '{chave}'"
