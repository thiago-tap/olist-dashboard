"""
Módulo de Análise de Categorias e Performance de Entrega — Aba 5 do Dashboard.

Responde às seguintes perguntas de negócio:
    1. Quais categorias de produto geram mais receita? (com filtro por ano)
    2. Existe correlação entre o tempo de entrega e a nota de avaliação?
    3. Como é a distribuição das avaliações dos clientes?
    4. Como evoluiu a receita das principais categorias ao longo do tempo?

Visualizações:
    - Barras horizontais : Top 15 categorias por receita total (com filtro de ano)
    - Box plot           : Distribuição dos dias de entrega por nota de avaliação
    - Barras verticais   : Distribuição das notas de avaliação (1 a 5 estrelas)
    - Linhas temporais   : Evolução mensal da receita das Top 5 categorias
"""

import pandas as pd
import plotly.graph_objects as go

from src.chart_utils import COLORS, SEQUENTIAL_PURPLE, apply_dark_theme, fig_to_html, make_year_buttons
from src.data_loader import DataBundle


def _top15_categorias(df: pd.DataFrame) -> pd.DataFrame:
    """Agrupa por categoria e retorna as 15 mais rentáveis, ordenadas crescente."""
    return (
        df.groupby("product_category_name_english")
        .agg(
            revenue=("payment_value", "sum"),
            orders=("order_id", "count"),
            avg_review=("review_score", "mean"),
        )
        .sort_values("revenue", ascending=False)
        .head(15)
        .reset_index()
        .sort_values("revenue")  # Crescente para barras horizontais (maior no topo)
    )


def build_categories(bundle: DataBundle) -> dict:
    """
    Constrói os 4 gráficos de análise de categorias e performance de entrega.

    Retorna:
        dict com as chaves:
            top_categories_html  : HTML do ranking de categorias por receita
            delivery_box_html    : HTML do box plot de entrega vs avaliação
            review_dist_html     : HTML da distribuição de avaliações
            monthly_category_html: HTML da evolução mensal das Top 5 categorias
            insights             : lista de insights textuais para exibição na aba
    """
    # Filtra apenas pedidos entregues
    entregues = bundle.master[bundle.master["order_status"] == "delivered"].copy()

    # =========================================================================
    # PREPARAÇÃO DOS DADOS
    # Une itens de pedido (categoria) com pedidos entregues (receita, avaliação, etc.)
    # =========================================================================
    itens_com_pedidos = (
        bundle.items[["order_id", "product_category_name_english"]]
        .merge(
            entregues[["order_id", "payment_value", "review_score",
                       "delivery_days", "order_purchase_timestamp"]],
            on="order_id",
            how="inner",
        )
    )

    # =========================================================================
    # GRÁFICO 1 — TOP 15 CATEGORIAS POR RECEITA (com filtro de ano)
    # Um trace por grupo (Todos + anos disponíveis). O updatemenus alterna
    # a visibilidade para filtrar a visão por período.
    # =========================================================================
    anos = sorted(itens_com_pedidos["order_purchase_timestamp"].dt.year.unique())
    labels_ano = ["Todos"] + [str(a) for a in anos]

    fig_categorias = go.Figure()
    for i, label in enumerate(labels_ano):
        if label == "Todos":
            subset = itens_com_pedidos
        else:
            subset = itens_com_pedidos[
                itens_com_pedidos["order_purchase_timestamp"].dt.year == int(label)
            ]

        top = _top15_categorias(subset)
        fig_categorias.add_trace(
            go.Bar(
                y=top["product_category_name_english"],
                x=top["revenue"],
                orientation="h",
                name=label,
                visible=(i == 0),
                showlegend=False,
                marker=dict(
                    color=top["revenue"],
                    colorscale=[[0, COLORS["card_border"]], [1, COLORS["accent_purple"]]],
                    showscale=False,
                ),
                text=top["revenue"].apply(lambda v: f"R$ {v / 1e6:.1f}M"),
                textposition="outside",
                textfont=dict(color=COLORS["text_muted"], size=11),
                hovertemplate=(
                    "<b>%{y}</b><br>"
                    "Receita: R$ %{x:,.0f}<br>"
                    "Pedidos: %{customdata[0]:,}<br>"
                    "Avaliacao Media: %{customdata[1]:.2f}<extra></extra>"
                ),
                customdata=list(zip(top["orders"], top["avg_review"])),
            )
        )

    apply_dark_theme(fig_categorias, "Top 15 Categorias por Receita", altura=480)
    fig_categorias.update_xaxes(tickprefix="R$ ", tickformat=",.0f", title_text="Receita Total")
    fig_categorias.update_yaxes(title_text="")
    fig_categorias.update_layout(
        margin=dict(l=160, r=100, t=70, b=40),
        updatemenus=[make_year_buttons(labels_ano)],
    )

    # =========================================================================
    # GRÁFICO 2 — BOX PLOT: TEMPO DE ENTREGA VS NOTA DE AVALIAÇÃO
    # Filtramos delivery_days entre 1 e 60 dias para remover outliers extremos.
    # =========================================================================
    dados_entrega = entregues[
        entregues["delivery_days"].between(1, 60) &
        entregues["review_score"].notna()
    ].copy()

    dados_entrega["review_label"] = dados_entrega["review_score"].apply(
        lambda s: f"Nota {int(s)}"
    )

    ordem_notas = ["Nota 1", "Nota 2", "Nota 3", "Nota 4", "Nota 5"]
    cores_notas = {
        "Nota 1": COLORS["accent_red"],
        "Nota 2": COLORS["accent_orange"],
        "Nota 3": "#eab308",
        "Nota 4": COLORS["accent_green"],
        "Nota 5": COLORS["accent_blue"],
    }

    fig_entrega = go.Figure()
    for nota in ordem_notas:
        subconjunto = dados_entrega[dados_entrega["review_label"] == nota]
        if subconjunto.empty:
            continue
        fig_entrega.add_trace(
            go.Box(
                y=subconjunto["delivery_days"],
                name=nota,
                marker_color=cores_notas.get(nota, COLORS["accent_blue"]),
                line=dict(color=cores_notas.get(nota, COLORS["accent_blue"])),
                boxmean=True,  # Exibe a média além da mediana (linha tracejada)
                hovertemplate=(
                    f"<b>{nota}</b><br>"
                    "Entrega: %{y} dias<extra></extra>"
                ),
            )
        )
    apply_dark_theme(fig_entrega, "Tempo de Entrega por Nota de Avaliacao", altura=420)
    fig_entrega.update_yaxes(title_text="Dias para Entrega")
    fig_entrega.update_xaxes(title_text="Nota de Avaliacao")

    # =========================================================================
    # GRÁFICO 3 — DISTRIBUIÇÃO DAS AVALIAÇÕES (BARRAS VERTICAIS)
    # =========================================================================
    contagem_notas = (
        entregues["review_score"]
        .apply(lambda s: int(round(s)) if pd.notna(s) else None)
        .dropna()
        .value_counts()
        .sort_index()
        .reset_index()
    )
    contagem_notas.columns = ["score", "count"]
    contagem_notas["pct"] = contagem_notas["count"] / contagem_notas["count"].sum() * 100

    cores_estrelas = [
        COLORS["accent_red"],
        COLORS["accent_orange"],
        "#eab308",
        COLORS["accent_green"],
        COLORS["accent_blue"],
    ]

    fig_avaliacoes = go.Figure()
    fig_avaliacoes.add_trace(
        go.Bar(
            x=contagem_notas["score"].apply(lambda s: f"Nota {s}"),
            y=contagem_notas["count"],
            marker_color=cores_estrelas[:len(contagem_notas)],
            text=contagem_notas["pct"].apply(lambda p: f"{p:.1f}%"),
            textposition="outside",
            textfont=dict(color=COLORS["text_muted"]),
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Pedidos: %{y:,}<br>"
                "Participacao: %{text}<extra></extra>"
            ),
        )
    )
    apply_dark_theme(fig_avaliacoes, "Distribuicao das Avaliacoes", altura=360)
    fig_avaliacoes.update_yaxes(title_text="Numero de Pedidos")
    fig_avaliacoes.update_xaxes(title_text="")

    # =========================================================================
    # GRÁFICO 4 — EVOLUÇÃO MENSAL DAS TOP 5 CATEGORIAS (LINHAS)
    # =========================================================================
    top5_nomes = (
        itens_com_pedidos
        .groupby("product_category_name_english")["payment_value"]
        .sum()
        .nlargest(5)
        .index.tolist()
    )

    top5_mensal = (
        itens_com_pedidos[
            itens_com_pedidos["product_category_name_english"].isin(top5_nomes)
        ]
        .assign(
            month=lambda d: d["order_purchase_timestamp"].dt.to_period("M").astype(str)
        )
        .groupby(["month", "product_category_name_english"])["payment_value"]
        .sum()
        .reset_index()
        .sort_values("month")
    )

    cores_linhas = [
        COLORS["accent_blue"],
        COLORS["accent_purple"],
        COLORS["accent_green"],
        COLORS["accent_orange"],
        COLORS["accent_red"],
    ]

    fig_top5 = go.Figure()
    for i, categoria in enumerate(top5_nomes):
        dados_cat = top5_mensal[top5_mensal["product_category_name_english"] == categoria]
        fig_top5.add_trace(
            go.Scatter(
                x=dados_cat["month"],
                y=dados_cat["payment_value"],
                mode="lines+markers",
                name=categoria,
                line=dict(color=cores_linhas[i % len(cores_linhas)], width=2),
                marker=dict(size=4),
                hovertemplate=f"<b>{categoria}</b><br>%{{x}}<br>R$ %{{y:,.0f}}<extra></extra>",
            )
        )
    apply_dark_theme(fig_top5, "Evolucao Mensal das Top 5 Categorias", altura=380)
    fig_top5.update_yaxes(title_text="Receita (R$)", tickprefix="R$ ", tickformat=",.0f")
    fig_top5.update_xaxes(title_text="")
    fig_top5.update_layout(legend=dict(orientation="h", y=-0.15))

    # =========================================================================
    # INSIGHTS TEXTUAIS
    # =========================================================================
    insights = []

    # Insight 1 — Categoria líder em receita
    top_all = _top15_categorias(itens_com_pedidos)
    if not top_all.empty:
        lider = top_all.iloc[-1]  # Ordenação crescente: última linha = maior receita
        insights.append({
            "icon": "📦",
            "label": "Categoria lider em receita",
            "value": f"{lider['product_category_name_english']} — R$ {lider['revenue'] / 1e6:.1f}M",
            "color": "purple",
        })

    # Insight 2 — Nota média: entrega rápida (≤5 dias) vs entrega lenta (>15 dias)
    rapida = dados_entrega[dados_entrega["delivery_days"] <= 5]["review_score"].mean()
    lenta  = dados_entrega[dados_entrega["delivery_days"] > 15]["review_score"].mean()
    if pd.notna(rapida) and pd.notna(lenta):
        insights.append({
            "icon": "🚚",
            "label": "Nota: entrega <=5 dias vs >15 dias",
            "value": f"{rapida:.2f} vs {lenta:.2f} estrelas",
            "color": "green",
        })

    # Insight 3 — % de avaliações com nota máxima (5 estrelas)
    pct_nota5 = contagem_notas[contagem_notas["score"] == 5]["pct"].values
    if len(pct_nota5) > 0:
        insights.append({
            "icon": "⭐",
            "label": "Avaliacoes com nota 5",
            "value": f"{pct_nota5[0]:.1f}% dos pedidos",
            "color": "orange",
        })

    return {
        "top_categories_html":   fig_to_html(fig_categorias),
        "delivery_box_html":     fig_to_html(fig_entrega),
        "review_dist_html":      fig_to_html(fig_avaliacoes),
        "monthly_category_html": fig_to_html(fig_top5),
        "insights":              insights,
    }
