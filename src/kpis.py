"""
Módulo de KPIs Gerais — Aba 1 do Dashboard.

Calcula e visualiza os indicadores-chave de desempenho (KPIs) do e-commerce:
- Receita total, número de pedidos, ticket médio e avaliação média
- Taxa de entrega no prazo e tempo mediano de entrega
- Gráfico de linha: evolução da receita mensal
- Gráfico de barras: volume de pedidos por mês
- Gráfico de pizza (donut): receita por forma de pagamento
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
)
from src.data_loader import DataBundle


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
    """
    df = bundle.master

    # Filtra apenas pedidos entregues — base para todos os cálculos desta aba
    entregues = df[df["order_status"] == "delivered"].copy()

    # =========================================================================
    # CÁLCULO DOS KPIs
    # Cada métrica é calculada sobre os pedidos entregues e formatada para
    # exibição nos cards do dashboard.
    # =========================================================================

    receita_total     = entregues["payment_value"].sum()          # Soma de todos os pagamentos
    total_pedidos     = len(entregues)                            # Contagem de pedidos entregues
    ticket_medio      = entregues["payment_value"].mean()         # Valor médio por pedido
    avaliacao_media   = entregues["review_score"].mean()          # Média das notas (1–5)

    # Taxa de entrega no prazo: % de pedidos onde is_late == False
    # fillna(False) trata pedidos sem data de entrega registrada como "no prazo"
    taxa_no_prazo     = (~entregues["is_late"].fillna(False)).mean() * 100

    # Mediana dos dias de entrega (mais robusta que a média para esta métrica)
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
    # AGRUPAMENTO MENSAL
    # Agrupa os pedidos por mês (período) para construir as séries temporais.
    # dt.to_period("M") converte timestamps em períodos mensais (ex: 2017-09).
    # =========================================================================
    mensal = (
        entregues
        .groupby(entregues["order_purchase_timestamp"].dt.to_period("M"))
        .agg(
            revenue=("payment_value", "sum"),   # Receita total do mês
            orders=("order_id", "count"),       # Número de pedidos do mês
        )
        .reset_index()
    )
    # Converte o período para string para ser usado como eixo X no Plotly
    mensal["month_str"] = mensal["order_purchase_timestamp"].astype(str)
    mensal = mensal.sort_values("month_str")  # Garante ordem cronológica

    # =========================================================================
    # GRÁFICO 1 — LINHA DE RECEITA MENSAL
    # Scatter com fill "tozeroy" cria a área preenchida sob a linha.
    # A área tem opacidade baixa (0.08) para não poluir a visualização.
    # =========================================================================
    fig_receita = go.Figure()
    fig_receita.add_trace(
        go.Scatter(
            x=mensal["month_str"],
            y=mensal["revenue"],
            mode="lines+markers",                          # Linha + pontos nos meses
            name="Receita",
            line=dict(color=COLORS["accent_blue"], width=2.5),
            marker=dict(size=5, color=COLORS["accent_blue"]),
            fill="tozeroy",                                # Preenche até o eixo X
            fillcolor="rgba(0, 212, 255, 0.08)",           # Azul com 8% de opacidade
            hovertemplate="<b>%{x}</b><br>Receita: R$ %{y:,.0f}<extra></extra>",
        )
    )
    apply_dark_theme(fig_receita, "Receita Mensal (R$)", altura=380)
    fig_receita.update_yaxes(tickprefix="R$ ", tickformat=",.0f")

    # =========================================================================
    # GRÁFICO 2 — BARRAS DE VOLUME DE PEDIDOS
    # Usa escala de cor para destacar os meses com maior volume (mais claro = mais pedidos).
    # =========================================================================
    fig_pedidos = go.Figure()
    fig_pedidos.add_trace(
        go.Bar(
            x=mensal["month_str"],
            y=mensal["orders"],
            name="Pedidos",
            marker=dict(
                color=mensal["orders"],
                # Gradiente: card escuro (baixo volume) → roxo (alto volume)
                colorscale=[[0, COLORS["card"]], [1, COLORS["accent_purple"]]],
                showscale=False,
            ),
            hovertemplate="<b>%{x}</b><br>Pedidos: %{y:,}<extra></extra>",
        )
    )
    apply_dark_theme(fig_pedidos, "Volume de Pedidos por Mês", altura=380)

    # =========================================================================
    # GRÁFICO 3 — DONUT DE FORMAS DE PAGAMENTO
    # Mostra a distribuição da RECEITA (não dos pedidos) por forma de pagamento.
    # Juntamos o DataFrame de pagamentos com o status do pedido para filtrar
    # apenas pagamentos de pedidos entregues.
    # =========================================================================
    pagamentos_entregues = (
        bundle.payments
        .merge(
            bundle.orders[["order_id", "order_status"]],
            on="order_id",
            how="left",
        )
        .query("order_status == 'delivered'")   # Apenas pedidos entregues
        .groupby("payment_type")["payment_value"]
        .sum()
        .sort_values(ascending=False)
        .reset_index()
    )

    # Mapeamento das chaves técnicas para rótulos em português
    mapa_pagamento = {
        "credit_card": "Cartão de Crédito",
        "boleto": "Boleto",
        "voucher": "Voucher",
        "debit_card": "Cartão de Débito",
        "not_defined": "Não Definido",
    }
    pagamentos_entregues["label"] = pagamentos_entregues["payment_type"].map(
        mapa_pagamento
    ).fillna(pagamentos_entregues["payment_type"])  # Fallback: mantém o valor original

    fig_pagamento = go.Figure()
    fig_pagamento.add_trace(
        go.Pie(
            labels=pagamentos_entregues["label"],
            values=pagamentos_entregues["payment_value"],
            hole=0.55,  # Buraco central = donut chart (mais moderno que pizza sólida)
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
    fig_pagamento.update_layout(legend=dict(orientation="v", x=1.0, y=0.5))

    return {
        "kpis":               kpis,
        "revenue_html":       fig_to_html(fig_receita),
        "orders_html":        fig_to_html(fig_pedidos),
        "payment_types_html": fig_to_html(fig_pagamento),
    }
