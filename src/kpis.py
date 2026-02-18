"""
Módulo de KPIs Gerais — Aba 1 do Dashboard.

Calcula e visualiza os indicadores-chave de desempenho (KPIs) do e-commerce:
- Receita total, número de pedidos, ticket médio e avaliação média
- Taxa de entrega no prazo e tempo mediano de entrega
- Gráfico de linha: evolução da receita mensal (com filtro por ano)
- Gráfico de barras: volume de pedidos por mês (com filtro por ano)
- Gráfico de pizza (donut): receita por forma de pagamento (com filtro por ano)
- Insights textuais: crescimento anual, mês pico e cobertura de avaliações
"""

from typing import Any

import pandas as pd
import plotly.graph_objects as go

from src.chart_utils import (
    COLORS,
    apply_dark_theme,
    fig_to_html,
    format_currency,
    format_number,
    make_year_buttons,
)
from src.data_loader import DataBundle


def _agregar_mensal(df: pd.DataFrame) -> pd.DataFrame:
    """Agrupa um DataFrame de pedidos por mês e calcula receita e volume."""
    mensal = (
        df.groupby(df["order_purchase_timestamp"].dt.to_period("M"))
        .agg(
            revenue=("payment_value", "sum"),
            orders=("order_id", "count"),
        )
        .reset_index()
    )
    mensal["month_str"] = mensal["order_purchase_timestamp"].astype(str)
    return mensal.sort_values("month_str")


def build_kpis(bundle: DataBundle) -> dict[str, Any]:
    """
    Constrói os KPIs e gráficos de visão geral para a Aba 1.

    Filtramos apenas pedidos com status 'delivered' (entregues) pois esses
    representam transações concluídas com receita confirmada.

    Retorna:
        dict com as chaves:
            kpis              : dicionário com os valores formatados dos 6 KPIs
            revenue_html      : HTML do gráfico de linha de receita mensal
            orders_html       : HTML do gráfico de barras de pedidos mensais
            payment_types_html: HTML do gráfico donut de formas de pagamento
            insights          : lista de insights textuais para exibição na aba
    """
    df = bundle.master

    # Filtra apenas pedidos entregues — base para todos os cálculos desta aba
    entregues = df[df["order_status"] == "delivered"].copy()

    # =========================================================================
    # CÁLCULO DOS KPIs
    # Cada métrica é calculada sobre os pedidos entregues e formatada para
    # exibição nos cards do dashboard.
    # =========================================================================

    receita_total     = entregues["payment_value"].sum()
    total_pedidos     = len(entregues)
    ticket_medio      = entregues["payment_value"].mean()
    avaliacao_media   = entregues["review_score"].mean()
    taxa_no_prazo     = (~entregues["is_late"].fillna(False)).mean() * 100
    prazo_mediano     = entregues["delivery_days"].median()

    kpis = {
        "total_revenue":    format_currency(receita_total),
        "total_orders":     format_number(total_pedidos),
        "avg_order_value":  format_currency(ticket_medio),
        "avg_review":       f"{avaliacao_media:.2f} / 5.0",
        "on_time_rate":     f"{taxa_no_prazo:.1f}%",
        "avg_delivery_days": f"{prazo_mediano:.0f} dias",
    }

    # =========================================================================
    # PREPARAÇÃO DOS GRUPOS POR ANO
    # Criamos um grupo "Todos" (dados completos) e um grupo para cada ano
    # disponível no dataset. Cada gráfico terá um trace por grupo.
    # =========================================================================
    anos = sorted(entregues["order_purchase_timestamp"].dt.year.unique())
    labels_ano = ["Todos"] + [str(a) for a in anos]

    def _subset(label: str) -> pd.DataFrame:
        """Retorna o subconjunto de dados para o label de ano informado."""
        if label == "Todos":
            return entregues
        return entregues[entregues["order_purchase_timestamp"].dt.year == int(label)]

    # =========================================================================
    # GRÁFICO 1 — LINHA DE RECEITA MENSAL (com filtro de ano)
    # Um trace por grupo (Todos, 2016, 2017, 2018). O updatemenus alterna
    # a visibilidade dos traces conforme o botão clicado.
    # =========================================================================
    fig_receita = go.Figure()
    for i, label in enumerate(labels_ano):
        mensal = _agregar_mensal(_subset(label))
        fig_receita.add_trace(
            go.Scatter(
                x=mensal["month_str"],
                y=mensal["revenue"],
                mode="lines+markers",
                name=label,
                visible=(i == 0),   # Apenas "Todos" visível inicialmente
                showlegend=False,
                line=dict(color=COLORS["accent_blue"], width=2.5),
                marker=dict(size=5, color=COLORS["accent_blue"]),
                fill="tozeroy",
                fillcolor="rgba(0, 212, 255, 0.08)",
                hovertemplate="<b>%{x}</b><br>Receita: R$ %{y:,.0f}<extra></extra>",
            )
        )
    apply_dark_theme(fig_receita, "Receita Mensal (R$)", altura=380)
    fig_receita.update_yaxes(tickprefix="R$ ", tickformat=",.0f")
    fig_receita.update_layout(
        updatemenus=[make_year_buttons(labels_ano)],
        margin=dict(l=50, r=30, t=70, b=50),  # Margem superior extra para os botões
    )

    # =========================================================================
    # GRÁFICO 2 — BARRAS DE VOLUME DE PEDIDOS (com filtro de ano)
    # =========================================================================
    fig_pedidos = go.Figure()
    for i, label in enumerate(labels_ano):
        mensal = _agregar_mensal(_subset(label))
        fig_pedidos.add_trace(
            go.Bar(
                x=mensal["month_str"],
                y=mensal["orders"],
                name=label,
                visible=(i == 0),
                showlegend=False,
                marker=dict(
                    color=mensal["orders"],
                    colorscale=[[0, COLORS["card"]], [1, COLORS["accent_purple"]]],
                    showscale=False,
                ),
                hovertemplate="<b>%{x}</b><br>Pedidos: %{y:,}<extra></extra>",
            )
        )
    apply_dark_theme(fig_pedidos, "Volume de Pedidos por Mes", altura=380)
    fig_pedidos.update_layout(
        updatemenus=[make_year_buttons(labels_ano)],
        margin=dict(l=50, r=30, t=70, b=50),
    )

    # =========================================================================
    # GRÁFICO 3 — DONUT DE FORMAS DE PAGAMENTO (com filtro de ano)
    # Para cada grupo de ano, calculamos a distribuição da receita por
    # forma de pagamento. O trace correspondente é ativado pelo botão.
    # =========================================================================
    mapa_pagamento = {
        "credit_card": "Cartao de Credito",
        "boleto": "Boleto",
        "voucher": "Voucher",
        "debit_card": "Cartao de Debito",
        "not_defined": "Nao Definido",
    }

    fig_pagamento = go.Figure()
    for i, label in enumerate(labels_ano):
        subset = _subset(label)
        pag = (
            bundle.payments
            .merge(bundle.orders[["order_id", "order_status"]], on="order_id", how="left")
            .query("order_status == 'delivered'")
        )
        if label != "Todos":
            # Filtra pagamentos pelo ano dos pedidos entregues no subset
            ids_subset = set(subset["order_id"])
            pag = pag[pag["order_id"].isin(ids_subset)]

        pag_agrupado = (
            pag.groupby("payment_type")["payment_value"]
            .sum()
            .sort_values(ascending=False)
            .reset_index()
        )
        pag_agrupado["label"] = pag_agrupado["payment_type"].map(mapa_pagamento).fillna(
            pag_agrupado["payment_type"]
        )

        fig_pagamento.add_trace(
            go.Pie(
                labels=pag_agrupado["label"],
                values=pag_agrupado["payment_value"],
                hole=0.55,
                visible=(i == 0),
                name=label,
                marker=dict(
                    colors=[
                        COLORS["accent_blue"],
                        COLORS["accent_purple"],
                        COLORS["accent_green"],
                        COLORS["accent_orange"],
                        COLORS["accent_red"],
                    ]
                ),
                textfont=dict(color=COLORS["text"]),
                hovertemplate="<b>%{label}</b><br>Receita: R$ %{value:,.0f}<br>%{percent}<extra></extra>",
            )
        )
    apply_dark_theme(fig_pagamento, "Receita por Forma de Pagamento", altura=380)
    fig_pagamento.update_layout(
        legend=dict(orientation="v", x=1.0, y=0.5),
        updatemenus=[make_year_buttons(labels_ano)],
        margin=dict(l=50, r=30, t=70, b=50),
    )

    # =========================================================================
    # INSIGHTS TEXTUAIS
    # Calculamos métricas de negócio relevantes para exibição como cards
    # de destaque no topo da aba. Cada insight é um dict com icon, label,
    # value e color para ser renderizado pelo template Jinja2.
    # =========================================================================
    insights = []

    # Insight 1 — Crescimento de receita 2017→2018
    # Calculamos a receita total de cada ano e medimos o crescimento percentual.
    receita_por_ano = (
        entregues.groupby(entregues["order_purchase_timestamp"].dt.year)["payment_value"]
        .sum()
    )
    if 2017 in receita_por_ano.index and 2018 in receita_por_ano.index:
        crescimento = (receita_por_ano[2018] - receita_por_ano[2017]) / receita_por_ano[2017] * 100
        sinal = "+" if crescimento >= 0 else ""
        insights.append({
            "icon": "📈",
            "label": "Crescimento Receita 2017→2018",
            "value": f"{sinal}{crescimento:.1f}%",
            "color": "green" if crescimento >= 0 else "red",
        })

    # Insight 2 — Mês pico de receita (maior receita em um único mês)
    mensal_todos = _agregar_mensal(entregues)
    if not mensal_todos.empty:
        idx_pico = mensal_todos["revenue"].idxmax()
        mes_pico = mensal_todos.loc[idx_pico, "month_str"]
        val_pico = mensal_todos.loc[idx_pico, "revenue"]
        insights.append({
            "icon": "🏆",
            "label": "Mes Pico de Receita",
            "value": f"{mes_pico} — {format_currency(val_pico)}",
            "color": "blue",
        })

    # Insight 3 — % de pedidos que possuem avaliação registrada
    pct_com_avaliacao = entregues["review_score"].notna().mean() * 100
    insights.append({
        "icon": "⭐",
        "label": "Pedidos com Avaliacao",
        "value": f"{pct_com_avaliacao:.1f}%",
        "color": "orange",
    })

    return {
        "kpis":               kpis,
        "revenue_html":       fig_to_html(fig_receita),
        "orders_html":        fig_to_html(fig_pedidos),
        "payment_types_html": fig_to_html(fig_pagamento),
        "insights":           insights,
    }
