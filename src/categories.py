"""
Módulo de Análise de Categorias e Performance de Entrega — Aba 5 do Dashboard.

Responde às seguintes perguntas de negócio:
    1. Quais categorias de produto geram mais receita?
    2. Existe correlação entre o tempo de entrega e a nota de avaliação?
    3. Como é a distribuição das avaliações dos clientes?
    4. Como evoluiu a receita das principais categorias ao longo do tempo?

Visualizações:
    - Barras horizontais : Top 15 categorias por receita total
    - Box plot           : Distribuição dos dias de entrega por nota de avaliação
    - Barras verticais   : Distribuição das notas de avaliação (1 a 5 estrelas)
    - Linhas temporais   : Evolução mensal da receita das Top 5 categorias
"""

import pandas as pd
import plotly.graph_objects as go

from src.chart_utils import COLORS, SEQUENTIAL_PURPLE, apply_dark_theme, fig_to_html
from src.data_loader import DataBundle


def build_categories(bundle: DataBundle) -> dict:
    """
    Constrói os 4 gráficos de análise de categorias e performance de entrega.

    Retorna:
        dict com as chaves:
            top_categories_html  : HTML do ranking de categorias por receita
            delivery_box_html    : HTML do box plot de entrega vs avaliação
            review_dist_html     : HTML da distribuição de avaliações
            monthly_category_html: HTML da evolução mensal das Top 5 categorias
    """
    # Filtra apenas pedidos entregues
    entregues = bundle.master[bundle.master["order_status"] == "delivered"].copy()

    # =========================================================================
    # PREPARAÇÃO DOS DADOS
    # Para análise por categoria, precisamos unir os itens de pedido (que têm
    # a categoria do produto) com os pedidos entregues (que têm receita, avaliação
    # e tempo de entrega).
    #
    # bundle.items contém: order_id, product_category_name_english
    # entregues contém: order_id, payment_value, review_score, delivery_days, etc.
    #
    # INNER JOIN: mantém apenas pedidos que têm tanto itens quanto status entregue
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
    # GRÁFICO 1 — TOP 15 CATEGORIAS POR RECEITA (BARRAS HORIZONTAIS)
    # Agrupamos por categoria, calculamos receita total, pedidos e avaliação média.
    # Ordenamos de forma crescente para que a maior barra fique no topo do gráfico.
    # =========================================================================
    top_categorias = (
        itens_com_pedidos
        .groupby("product_category_name_english")
        .agg(
            revenue=("payment_value", "sum"),     # Receita total da categoria
            orders=("order_id", "count"),         # Número de pedidos
            avg_review=("review_score", "mean"),  # Avaliação média dos clientes
        )
        .sort_values("revenue", ascending=False)
        .head(15)          # Mantém apenas as 15 categorias mais rentáveis
        .reset_index()
        .sort_values("revenue")  # Ordena crescente para barras horizontais
    )

    fig_categorias = go.Figure()
    fig_categorias.add_trace(
        go.Bar(
            y=top_categorias["product_category_name_english"],  # Categorias no eixo Y
            x=top_categorias["revenue"],                        # Receita no eixo X
            orientation="h",  # Barras horizontais (mais fácil de ler nomes longos)
            marker=dict(
                color=top_categorias["revenue"],
                # Gradiente: categoria menos rentável mais escura, mais rentável mais clara
                colorscale=[[0, COLORS["card_border"]], [1, COLORS["accent_purple"]]],
                showscale=False,
            ),
            # Rótulo formatado em milhões à direita de cada barra
            text=top_categorias["revenue"].apply(lambda v: f"R$ {v / 1e6:.1f}M"),
            textposition="outside",
            textfont=dict(color=COLORS["text_muted"], size=11),
            # Tooltip com receita, pedidos e avaliação média
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Receita: R$ %{x:,.0f}<br>"
                "Pedidos: %{customdata[0]:,}<br>"
                "Avaliacao Media: %{customdata[1]:.2f}<extra></extra>"
            ),
            customdata=list(zip(top_categorias["orders"], top_categorias["avg_review"])),
        )
    )
    apply_dark_theme(fig_categorias, "Top 15 Categorias por Receita", altura=480)
    fig_categorias.update_xaxes(tickprefix="R$ ", tickformat=",.0f", title_text="Receita Total")
    fig_categorias.update_yaxes(title_text="")
    # Margem esquerda maior para acomodar os nomes das categorias
    fig_categorias.update_layout(margin=dict(l=160, r=100, t=50, b=40))

    # =========================================================================
    # GRÁFICO 2 — BOX PLOT: TEMPO DE ENTREGA VS NOTA DE AVALIAÇÃO
    # Cada "caixa" mostra a distribuição dos dias de entrega para uma nota.
    # O box plot revela que pedidos entregues mais rápido tendem a ter notas maiores.
    #
    # Filtramos delivery_days entre 1 e 60 dias para remover outliers extremos
    # que distorceriam a escala do gráfico.
    # =========================================================================
    dados_entrega = entregues[
        entregues["delivery_days"].between(1, 60) &  # Remove outliers de prazo
        entregues["review_score"].notna()             # Remove pedidos sem avaliação
    ].copy()

    # Cria o rótulo da avaliação com emoji de estrela para melhor visualização
    dados_entrega["review_label"] = dados_entrega["review_score"].apply(
        lambda s: f"Nota {int(s)}"
    )

    # Cores intuitivas: nota 1 = vermelho, nota 5 = azul (positivo)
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
    # Mostra quantos pedidos receberam cada nota (1 a 5 estrelas).
    # Espera-se uma distribuição "cauda esquerda pesada": maioria 5 estrelas.
    # =========================================================================
    contagem_notas = (
        entregues["review_score"]
        .apply(lambda s: int(round(s)) if pd.notna(s) else None)  # Arredonda para inteiro
        .dropna()
        .value_counts()
        .sort_index()    # Ordena de 1 a 5
        .reset_index()
    )
    contagem_notas.columns = ["score", "count"]
    # Calcula o percentual de cada nota sobre o total de avaliações
    contagem_notas["pct"] = contagem_notas["count"] / contagem_notas["count"].sum() * 100

    # Uma cor para cada estrela (1=vermelho, 2=laranja, 3=amarelo, 4=verde, 5=azul)
    cores_estrelas = [
        COLORS["accent_red"],
        COLORS["accent_orange"],
        "#eab308",
        COLORS["accent_green"],
        COLORS["accent_blue"],
    ]

    fig_avaliações = go.Figure()
    fig_avaliações.add_trace(
        go.Bar(
            x=contagem_notas["score"].apply(lambda s: f"Nota {s}"),
            y=contagem_notas["count"],
            marker_color=cores_estrelas[:len(contagem_notas)],
            # Rótulo com percentual acima de cada barra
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
    apply_dark_theme(fig_avaliações, "Distribuicao das Avaliacoes", altura=360)
    fig_avaliações.update_yaxes(title_text="Numero de Pedidos")
    fig_avaliações.update_xaxes(title_text="")

    # =========================================================================
    # GRÁFICO 4 — EVOLUÇÃO MENSAL DAS TOP 5 CATEGORIAS (LINHAS)
    # Mostra como a receita das 5 categorias mais rentáveis evolui mês a mês.
    # Permite identificar sazonalidade e tendências de crescimento por categoria.
    # =========================================================================

    # Primeiro: encontrar as 5 categorias com maior receita total
    top5_nomes = (
        itens_com_pedidos
        .groupby("product_category_name_english")["payment_value"]
        .sum()
        .nlargest(5)
        .index.tolist()
    )

    # Agrupamento mensal apenas para as 5 categorias selecionadas
    top5_mensal = (
        itens_com_pedidos[
            itens_com_pedidos["product_category_name_english"].isin(top5_nomes)
        ]
        .assign(
            # Converte timestamp para string de período mensal (ex: "2017-09")
            month=lambda d: d["order_purchase_timestamp"].dt.to_period("M").astype(str)
        )
        .groupby(["month", "product_category_name_english"])["payment_value"]
        .sum()
        .reset_index()
        .sort_values("month")  # Ordem cronológica para o eixo X
    )

    # Uma cor distinta para cada categoria no gráfico de linhas
    cores_linhas = [
        COLORS["accent_blue"],
        COLORS["accent_purple"],
        COLORS["accent_green"],
        COLORS["accent_orange"],
        COLORS["accent_red"],
    ]

    fig_top5 = go.Figure()
    for i, categoria in enumerate(top5_nomes):
        dados_cat = top5_mensal[
            top5_mensal["product_category_name_english"] == categoria
        ]
        fig_top5.add_trace(
            go.Scatter(
                x=dados_cat["month"],
                y=dados_cat["payment_value"],
                mode="lines+markers",  # Linha com pontos nos meses
                name=categoria,
                line=dict(color=cores_linhas[i % len(cores_linhas)], width=2),
                marker=dict(size=4),
                hovertemplate=f"<b>{categoria}</b><br>%{{x}}<br>R$ %{{y:,.0f}}<extra></extra>",
            )
        )
    apply_dark_theme(fig_top5, "Evolucao Mensal das Top 5 Categorias", altura=380)
    fig_top5.update_yaxes(title_text="Receita (R$)", tickprefix="R$ ", tickformat=",.0f")
    fig_top5.update_xaxes(title_text="")
    # Legenda na parte inferior para não sobrepor as linhas
    fig_top5.update_layout(legend=dict(orientation="h", y=-0.15))

    return {
        "top_categories_html":   fig_to_html(fig_categorias),
        "delivery_box_html":     fig_to_html(fig_entrega),
        "review_dist_html":      fig_to_html(fig_avaliações),
        "monthly_category_html": fig_to_html(fig_top5),
    }
