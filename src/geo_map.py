"""
Módulo de Análise Geográfica — Aba 2 do Dashboard.

Constrói visualizações da distribuição geográfica das vendas pelo Brasil:
- Mapa coroplético interativo: cada estado colorido pela receita total
- Gráfico de barras horizontais: ranking dos 10 estados com maior receita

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

from src.chart_utils import COLORS, SEQUENTIAL_BLUE, apply_dark_theme, fig_to_html
from src.data_loader import DataBundle

# Mapeamento de sigla → nome completo do estado
# Usado para exibir nomes amigáveis no tooltip do mapa e nas barras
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


def build_geo_map(bundle: DataBundle, geojson_path: str = "assets/brazil-states.geojson") -> dict:
    """
    Constrói o mapa coroplético e o ranking de estados por receita.

    Parâmetros:
        bundle       : DataBundle com os dados carregados
        geojson_path : Caminho para o arquivo GeoJSON dos estados brasileiros

    Retorna:
        dict com as chaves:
            choropleth_html  : HTML do mapa coroplético interativo
            top_states_html  : HTML do gráfico de barras com os 10 maiores estados
    """
    # Carrega o GeoJSON que define as fronteiras de cada estado brasileiro
    with open(geojson_path, encoding="utf-8") as f:
        geojson = json.load(f)

    # Filtra apenas pedidos entregues para análise de receita real
    entregues = bundle.master[bundle.master["order_status"] == "delivered"].copy()

    # =========================================================================
    # AGREGAÇÃO POR ESTADO
    # Agrupamos os pedidos pelo estado do cliente (customer_state) e calculamos
    # 4 métricas para cada estado — todas usadas nos tooltips do mapa.
    # =========================================================================
    por_estado = (
        entregues
        .groupby("customer_state")
        .agg(
            revenue=("payment_value", "sum"),    # Receita total do estado
            orders=("order_id", "count"),        # Número de pedidos
            avg_ticket=("payment_value", "mean"),# Ticket médio (valor por pedido)
            avg_review=("review_score", "mean"), # Avaliação média dos clientes
        )
        .reset_index()
    )

    # Adiciona o nome completo do estado para exibição
    por_estado["state_name"] = por_estado["customer_state"].map(NOMES_ESTADOS).fillna(
        por_estado["customer_state"]  # Fallback: usa a sigla se não encontrar o nome
    )

    # Colunas pré-formatadas para os tooltips (evita formatação no JS do Plotly)
    por_estado["revenue_fmt"]    = por_estado["revenue"].apply(lambda v: f"R$ {v:,.0f}")
    por_estado["avg_ticket_fmt"] = por_estado["avg_ticket"].apply(lambda v: f"R$ {v:.2f}")
    por_estado["avg_review_fmt"] = por_estado["avg_review"].apply(lambda v: f"{v:.2f}")

    # =========================================================================
    # GRÁFICO 1 — MAPA COROPLÉTICO DO BRASIL
    #
    # px.choropleth() cria o mapa vinculando:
    # - locations="customer_state" : siglas dos estados no DataFrame
    # - featureidkey="properties.sigla" : campo correspondente no GeoJSON
    # - color="revenue" : valor que determina a intensidade da cor
    #
    # fitbounds="locations" faz o Plotly centralizar automaticamente o mapa
    # no Brasil (sem mostrar o resto do mundo).
    # basemap_visible=False remove o mapa-múndi de fundo.
    # =========================================================================
    fig_mapa = px.choropleth(
        por_estado,
        geojson=geojson,
        locations="customer_state",         # Coluna do DataFrame com as siglas
        featureidkey="properties.sigla",    # Propriedade no GeoJSON que contém a sigla
        color="revenue",                    # Coluna que define a cor de cada estado
        color_continuous_scale=SEQUENTIAL_BLUE,  # Gradiente escuro → azul brilhante
        hover_name="state_name",            # Nome exibido em destaque no tooltip
        hover_data={
            "customer_state": False,        # Oculta a sigla do tooltip (já há o nome)
            "revenue_fmt": True,            # Exibe receita formatada
            "orders": True,                 # Exibe número de pedidos
            "avg_ticket_fmt": True,         # Exibe ticket médio
            "avg_review_fmt": True,         # Exibe avaliação média
        },
        labels={
            "revenue_fmt":    "Receita",
            "orders":         "Pedidos",
            "avg_ticket_fmt": "Ticket Médio",
            "avg_review_fmt": "Avaliação Média",
        },
        fitbounds="locations",  # Centraliza o mapa nos estados que têm dados
        basemap_visible=False,  # Remove o mapa-múndi de fundo
    )

    # Remove elementos visuais do fundo do mapa (oceano, rios, etc.)
    fig_mapa.update_geos(
        visible=False,      # Remove as linhas de costa do Plotly
        bgcolor=COLORS["bg"],
        showocean=False,
        showlakes=False,
        showrivers=False,
        showframe=False,
    )

    # Configurações de layout do mapa (sem o tema padrão — mapa tem config própria)
    fig_mapa.update_layout(
        paper_bgcolor=COLORS["bg"],
        geo=dict(bgcolor=COLORS["bg"]),
        margin=dict(l=0, r=0, t=50, b=0),  # Margens mínimas para maximizar o mapa
        height=520,
        title=dict(
            text="Receita por Estado",
            font=dict(size=15, color=COLORS["text"]),
            x=0.02,
        ),
        # Barra de escala de cores à direita do mapa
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
    # GRÁFICO 2 — BARRAS HORIZONTAIS: TOP 10 ESTADOS POR RECEITA
    # Ordenamos crescente para que a maior barra fique no topo (padrão para
    # gráficos de barras horizontais no Plotly).
    # =========================================================================
    top_estados = por_estado.nlargest(10, "revenue").copy()
    top_estados = top_estados.sort_values("revenue")  # Crescente: maior barra no topo

    fig_barras = go.Figure()
    fig_barras.add_trace(
        go.Bar(
            y=top_estados["state_name"],    # Eixo Y = nomes dos estados
            x=top_estados["revenue"],       # Eixo X = receita
            orientation="h",                # Barras horizontais (melhor para nomes longos)
            marker=dict(
                color=top_estados["revenue"],
                # Gradiente: estado com menor receita mais escuro, maior mais claro
                colorscale=[[0, COLORS["card_border"]], [1, COLORS["accent_blue"]]],
                showscale=False,
            ),
            # Rótulo formatado em milhões fora da barra
            text=top_estados["revenue"].apply(lambda v: f"R$ {v / 1e6:.1f}M"),
            textposition="outside",
            textfont=dict(color=COLORS["text_muted"], size=11),
            hovertemplate="<b>%{y}</b><br>Receita: R$ %{x:,.0f}<extra></extra>",
        )
    )
    apply_dark_theme(fig_barras, "Top 10 Estados por Receita", altura=380)
    fig_barras.update_xaxes(tickprefix="R$ ", tickformat=",.0f", title_text="Receita Total")
    fig_barras.update_yaxes(title_text="")
    # Margem esquerda maior para acomodar nomes de estados longos
    fig_barras.update_layout(margin=dict(l=120, r=80, t=50, b=40))

    return {
        "choropleth_html": fig_to_html(fig_mapa),
        "top_states_html": fig_to_html(fig_barras),
    }
