"""
Testes unitários para o módulo src/kpis.py.

Coberturas:
- build_kpis() retorna dict com todas as chaves esperadas
- KPIs têm tipos corretos (strings não vazias)
- Os 3 gráficos retornam HTML não vazio
- Insights contêm ao menos 1 item com as chaves corretas
"""

import pytest

from src.kpis import build_kpis


def test_build_kpis_retorna_chaves_corretas(mock_bundle):
    """build_kpis() deve retornar um dict com todas as chaves esperadas."""
    resultado = build_kpis(mock_bundle)

    assert "kpis" in resultado
    assert "revenue_html" in resultado
    assert "orders_html" in resultado
    assert "payment_types_html" in resultado
    assert "insights" in resultado


def test_kpis_sao_strings_nao_vazias(mock_bundle):
    """Todos os valores de KPI devem ser strings não vazias."""
    kpis = build_kpis(mock_bundle)["kpis"]

    campos_esperados = [
        "total_revenue", "total_orders", "avg_order_value",
        "avg_review", "on_time_rate", "avg_delivery_days",
    ]
    for campo in campos_esperados:
        assert campo in kpis, f"KPI '{campo}' ausente"
        assert isinstance(kpis[campo], str), f"KPI '{campo}' não é string"
        assert len(kpis[campo]) > 0, f"KPI '{campo}' está vazio"


def test_graficos_retornam_html(mock_bundle):
    """Os 3 gráficos devem retornar strings HTML com conteúdo Plotly."""
    resultado = build_kpis(mock_bundle)

    for chave in ["revenue_html", "orders_html", "payment_types_html"]:
        html = resultado[chave]
        assert isinstance(html, str), f"'{chave}' não é string"
        assert len(html) > 100, f"'{chave}' parece vazio ou muito curto"
        assert "plotly" in html.lower() or "<div" in html, \
            f"'{chave}' não parece ser HTML Plotly válido"


def test_insights_tem_estrutura_correta(mock_bundle):
    """Insights devem ser lista de dicts com as chaves: icon, label, value, color."""
    insights = build_kpis(mock_bundle)["insights"]

    assert isinstance(insights, list), "insights deve ser uma lista"
    assert len(insights) >= 1, "Deve haver ao menos 1 insight"

    for i, ins in enumerate(insights):
        for chave in ["icon", "label", "value", "color"]:
            assert chave in ins, f"Insight {i} sem chave '{chave}'"
            assert isinstance(ins[chave], str), f"Insight {i}['{chave}'] não é string"
