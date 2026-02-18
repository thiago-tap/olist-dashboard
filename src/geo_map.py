"""
Módulo de Análise Geográfica — Aba 2 do Dashboard.

Constrói visualizações da distribuição geográfica das vendas pelo Brasil:
- Mapa coroplético interativo: cada estado colorido pela receita total (período completo)
- Gráfico de barras horizontais: ranking dos 10 estados com filtro por ano
- Insights textuais: concentração de SP, dominância do top 3 e melhor estado em avaliação

Técnica principal — Choropleth com GeoJSON:
    O mapa usa o arquivo GeoJSON dos estados brasileiros. A propriedade
    "sigla" do GeoJSON (ex: "SP", "RJ") é vinculada à coluna "customer_state"
    do dataset via featureidkey="properties.sigla". Isso instrui o Plotly
    a colorir cada estado conforme o valor da receita correspondente.
"""

import json

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.chart_utils import COLORS, SEQUENTIAL_BLUE, apply_dark_theme, fig_to_html, make_year_buttons
from src.data_loader import DataBundle

# Mapeamento de sigla → nome completo do estado
NOMES_ESTADOS = {
    "AC": "Acre",             "AL": "Alagoas",          "AP": "Amapá",
    "AM": "Amazonas",         "BA": "Bahia",             "CE": "Ceará",
    "DF": "Distrito Federal", "ES": "Espírito Santo",    "GO": "Goiás",
    "MA": "Maranhão",         "MT": "Mato Grosso",       "MS": "Mato Grosso do Sul",
    "MG": "Minas Gerais",     "PA": "Pará",              "PB": "Paraíba",
    "PR": "Paraná",           "PE": "Pernambuco",        "PI": "Piauí",
    "RJ": "Rio de Janeiro",   "RN": "Rio Grande do Norte","RS": "Rio Grande do Sul",
    "RO": "Rondônia",         "RR": "Roraima",           "SC": "Santa Catarina",
    "SP": "São Paulo",        "SE": "Sergipe",           "TO": "Tocantins",
}


def _agregar_por_estado(df: pd.DataFrame) -> pd.DataFrame:
    """Agrega pedidos por estado e calcula receita, pedidos, ticket e avaliação."""
    por_estado = (
        df.groupby("customer_state")
        .agg(
            revenue=("payment_value", "sum"),
            orders=("order_id", "count"),
            avg_ticket=("payment_value", "mean"),
            avg_review=("review_score", "mean"),
        )
        .reset_index()
    )
    por_estado["state_name"] = por_estado["customer_state"].map(NOMES_ESTADOS).fillna(
        por_estado["customer_state"]
    )
    return por_estado


def build_geo_map(bundle: DataBundle, geojson_path: str = "assets/brazil-states.geojson") -> dict:
    """
    Constrói o mapa coroplético e o ranking de estados por receita.

    O mapa coroplético usa o período completo (todos os anos) para mostrar
    uma visão consolidada da distribuição geográfica. O gráfico de barras
    ao lado permite filtrar por ano via botões interativos.

    Parâmetros:
        bundle       : DataBundle com os dados carregados
        geojson_path : Caminho para o arquivo GeoJSON dos estados brasileiros

    Retorna:
        dict com as chaves:
            choropleth_html  : HTML do mapa coroplético interativo
            top_states_html  : HTML do gráfico de barras com os 10 maiores estados
            insights         : lista de insights textuais para exibição na aba
    """
    with open(geojson_path, encoding="utf-8") as f:
        geojson = json.load(f)

    entregues = bundle.master[bundle.master["order_status"] == "delivered"].copy()

    # =========================================================================
    # GRÁFICO 1 — MAPA COROPLÉTICO (período completo, sem filtro de ano)
    # O choropleth exibe a receita acumulada de todo o período. Múltiplos
    # traces não são suportados nativamente pelo px.choropleth de forma simples,
    # então usamos o período completo como visão consolidada.
    # =========================================================================
    por_estado_todos = _agregar_por_estado(entregues)
    por_estado_todos["revenue_fmt"]    = por_estado_todos["revenue"].apply(lambda v: f"R$ {v:,.0f}")
    por_estado_todos["avg_ticket_fmt"] = por_estado_todos["avg_ticket"].apply(lambda v: f"R$ {v:.2f}")
    por_estado_todos["avg_review_fmt"] = por_estado_todos["avg_review"].apply(lambda v: f"{v:.2f}")

    fig_mapa = px.choropleth(
        por_estado_todos,
        geojson=geojson,
        locations="customer_state",
        featureidkey="properties.sigla",
        color="revenue",
        color_continuous_scale=SEQUENTIAL_BLUE,
        hover_name="state_name",
        hover_data={
            "customer_state": False,
            "revenue_fmt": True,
            "orders": True,
            "avg_ticket_fmt": True,
            "avg_review_fmt": True,
        },
        labels={
            "revenue_fmt":    "Receita",
            "orders":         "Pedidos",
            "avg_ticket_fmt": "Ticket Médio",
            "avg_review_fmt": "Avaliação Média",
        },
        fitbounds="locations",
        basemap_visible=False,
    )

    fig_mapa.update_geos(
        visible=False,
        bgcolor=COLORS["bg"],
        showocean=False,
        showlakes=False,
        showrivers=False,
        showframe=False,
    )
    fig_mapa.update_layout(
        paper_bgcolor=COLORS["bg"],
        geo=dict(bgcolor=COLORS["bg"]),
        margin=dict(l=0, r=0, t=50, b=0),
        height=520,
        title=dict(
            text="Receita por Estado (2016–2018)",
            font=dict(size=15, color=COLORS["text"]),
            x=0.02,
        ),
        coloraxis_colorbar=dict(
            title="Receita (R$)",
            tickprefix="R$ ",
            tickformat=",.0f",
            tickfont=dict(color=COLORS["text_muted"]),
            title_font=dict(color=COLORS["text_muted"]),
            bgcolor=COLORS["card"],
            bordercolor=COLORS["card_border"],
            borderwidth=1,
        ),
        font=dict(color=COLORS["text"], family="'Inter', 'Segoe UI', sans-serif"),
    )

    # =========================================================================
    # GRÁFICO 2 — BARRAS HORIZONTAIS: TOP 10 ESTADOS (com filtro de ano)
    # Um trace por grupo (Todos + anos disponíveis). O updatemenus alterna
    # a visibilidade para filtrar a visão por período.
    # =========================================================================
    anos = sorted(entregues["order_purchase_timestamp"].dt.year.unique())
    labels_ano = ["Todos"] + [str(a) for a in anos]

    fig_barras = go.Figure()
    for i, label in enumerate(labels_ano):
        if label == "Todos":
            subset = entregues
        else:
            subset = entregues[entregues["order_purchase_timestamp"].dt.year == int(label)]

        por_estado = _agregar_por_estado(subset)
        top = por_estado.nlargest(10, "revenue").sort_values("revenue")

        fig_barras.add_trace(
            go.Bar(
                y=top["state_name"],
                x=top["revenue"],
                orientation="h",
                name=label,
                visible=(i == 0),
                showlegend=False,
                marker=dict(
                    color=top["revenue"],
                    colorscale=[[0, COLORS["card_border"]], [1, COLORS["accent_blue"]]],
                    showscale=False,
                ),
                text=top["revenue"].apply(lambda v: f"R$ {v / 1e6:.1f}M"),
                textposition="outside",
                textfont=dict(color=COLORS["text_muted"], size=11),
                hovertemplate="<b>%{y}</b><br>Receita: R$ %{x:,.0f}<extra></extra>",
            )
        )
    apply_dark_theme(fig_barras, "Top 10 Estados por Receita", altura=380)
    fig_barras.update_xaxes(tickprefix="R$ ", tickformat=",.0f", title_text="Receita Total")
    fig_barras.update_yaxes(title_text="")
    fig_barras.update_layout(
        margin=dict(l=120, r=80, t=70, b=40),
        updatemenus=[make_year_buttons(labels_ano)],
    )

    # =========================================================================
    # INSIGHTS TEXTUAIS
    # =========================================================================
    insights = []
    receita_total = por_estado_todos["revenue"].sum()

    # Insight 1 — Concentração de SP
    sp = por_estado_todos[por_estado_todos["customer_state"] == "SP"]
    if not sp.empty:
        pct_sp = sp["revenue"].values[0] / receita_total * 100
        insights.append({
            "icon": "🏙️",
            "label": "SP concentra da receita",
            "value": f"{pct_sp:.1f}% do total",
            "color": "blue",
        })

    # Insight 2 — Top 3 estados
    top3_pct = por_estado_todos.nlargest(3, "revenue")["revenue"].sum() / receita_total * 100
    top3_nomes = ", ".join(
        por_estado_todos.nlargest(3, "revenue")["customer_state"].tolist()
    )
    insights.append({
        "icon": "📊",
        "label": f"Top 3 estados ({top3_nomes})",
        "value": f"{top3_pct:.1f}% da receita",
        "color": "purple",
    })

    # Insight 3 — Estado com melhor avaliação média
    melhor = por_estado_todos.nlargest(1, "avg_review").iloc[0]
    insights.append({
        "icon": "⭐",
        "label": "Melhor avaliacao media",
        "value": f"{melhor['state_name']} — {melhor['avg_review']:.2f}/5.0",
        "color": "green",
    })

    return {
        "choropleth_html": fig_to_html(fig_mapa),
        "top_states_html": fig_to_html(fig_barras),
        "insights":        insights,
    }
