"""
Módulo de Análise de Cohort — Aba 4 do Dashboard.

A análise de cohort é uma técnica para medir a retenção de clientes ao longo
do tempo. Ela responde à pergunta:
    "Dos clientes que compraram pela primeira vez em determinado mês,
     quantos voltaram a comprar nos meses seguintes?"

Como funciona:
    1. Cada cliente é atribuído ao seu "cohort" = mês da primeira compra
    2. Calculamos quantos meses se passaram desde essa primeira compra (período)
    3. Montamos uma matriz: linhas = cohort, colunas = período (M+0, M+1, ...)
    4. Dividimos cada célula pelo tamanho do cohort inicial → % de retenção

Contexto do dataset Olist:
    O Olist é um marketplace onde a maioria dos clientes compra apenas 1 vez.
    Portanto, a retenção além do período M+0 será naturalmente baixa (< 5%).
    Isso não é um bug — é uma característica do negócio.

Visualizações:
    - Heatmap: matriz de retenção (linhas=cohort, colunas=período)
    - Barras: tamanho de cada cohort (novos clientes por mês)
"""

import pandas as pd
import plotly.graph_objects as go

from src.chart_utils import COLORS, apply_dark_theme, fig_to_html
from src.data_loader import DataBundle


def build_cohort(bundle: DataBundle) -> dict:
    """
    Constrói o heatmap de retenção por cohort e o gráfico de tamanho de cohorts.

    Retorna:
        dict com as chaves:
            heatmap_html : HTML do heatmap de retenção por cohort
            size_html    : HTML do gráfico de barras com novos clientes por mês
    """
    # Filtra apenas pedidos entregues — base consistente para a análise
    df = bundle.master[bundle.master["order_status"] == "delivered"].copy()

    # Usamos customer_unique_id (não customer_id) para rastrear corretamente
    # o mesmo cliente físico em múltiplas compras. O Olist gera um customer_id
    # diferente para cada compra, mas customer_unique_id identifica a pessoa.
    df["purchase_month"] = df["order_purchase_timestamp"].dt.to_period("M")

    # =========================================================================
    # ETAPA 1 — ATRIBUIR CADA CLIENTE AO SEU COHORT
    # O cohort de um cliente é o mês de sua PRIMEIRA compra.
    # Usamos groupby + min() para encontrar o mês mais antigo de cada cliente.
    # =========================================================================
    primeira_compra = (
        df.groupby("customer_unique_id")["purchase_month"]
        .min()
        .rename("cohort_month")  # Renomeia para clareza no merge
    )
    # Adiciona a coluna cohort_month ao DataFrame principal via join
    df = df.join(primeira_compra, on="customer_unique_id")

    # =========================================================================
    # ETAPA 2 — CALCULAR O NÚMERO DO PERÍODO
    # O período representa quantos meses se passaram desde a primeira compra.
    # Período 0 = mês da primeira compra (aquisição)
    # Período 1 = mês seguinte à primeira compra
    # Período N = N meses após a primeira compra
    #
    # Fórmula: (mês_atual - mês_do_cohort) em dias ÷ 30 ≈ número de meses
    # clip(lower=0) garante que não haja períodos negativos por imprecisão
    # =========================================================================
    df["period_number"] = (
        (
            df["purchase_month"].dt.to_timestamp()
            - df["cohort_month"].dt.to_timestamp()
        ).dt.days // 30
    ).clip(lower=0)

    # =========================================================================
    # ETAPA 3 — CONSTRUIR A TABELA PIVÔ
    # Linhas: cohort_month (cada linha é um mês de aquisição)
    # Colunas: period_number (0, 1, 2, ... N)
    # Valores: número de clientes únicos ativos naquele período
    #
    # Limitamos a 12 períodos (1 ano) para manter o heatmap legível.
    # =========================================================================
    tabela_cohort = (
        df.groupby(["cohort_month", "period_number"])["customer_unique_id"]
        .nunique()                   # Conta clientes únicos (não pedidos)
        .unstack(fill_value=0)       # Transforma períodos em colunas
    )
    # Filtra apenas os primeiros 12 períodos
    tabela_cohort = tabela_cohort[[c for c in tabela_cohort.columns if c <= 12]]

    # Tamanho de cada cohort = coluna 0 (clientes adquiridos no mês M+0)
    tamanhos_cohort = tabela_cohort[0].rename("cohort_size")

    # =========================================================================
    # ETAPA 4 — CALCULAR PERCENTUAL DE RETENÇÃO
    # Divide cada célula pelo tamanho do cohort (coluna 0).
    # Multiplica por 100 para obter porcentagem.
    # Ex: cohort de 1000 clientes, 50 voltaram em M+2 → 5.0% de retenção
    # =========================================================================
    retencao = tabela_cohort.divide(tabela_cohort[0], axis=0).multiply(100)

    # Converte o índice de Period para string para exibição no gráfico
    retencao.index      = retencao.index.astype(str)
    tabela_cohort.index = tabela_cohort.index.astype(str)

    # =========================================================================
    # GRÁFICO 1 — HEATMAP DE RETENÇÃO
    # Cada célula mostra a % de retenção com cor e texto.
    # Células com 0% ficam quase pretas (sem retenção).
    # Células com 100% ficam no azul mais brilhante (cohort inicial).
    # =========================================================================
    valores_z = retencao.values
    # Texto exibido dentro de cada célula: "X.X%" ou vazio se zero/nulo
    texto_celulas = [
        [f"{v:.1f}%" if not pd.isna(v) and v > 0 else "" for v in linha]
        for linha in valores_z
    ]

    fig_heatmap = go.Figure(
        data=go.Heatmap(
            z=valores_z,
            x=[f"M+{c}" for c in retencao.columns],  # Eixo X: M+0, M+1, ... M+12
            y=retencao.index,                          # Eixo Y: mês do cohort
            # Escala de cor: preto (0%) → azul escuro → azul médio → roxo → ciano (100%)
            colorscale=[
                [0.0,  COLORS["card"]],
                [0.03, "#1e3a4a"],
                [0.1,  "#1d4ed8"],
                [0.3,  COLORS["accent_purple"]],
                [1.0,  COLORS["accent_blue"]],
            ],
            zmin=0,
            zmax=100,
            text=texto_celulas,
            texttemplate="%{text}",
            textfont=dict(size=10, color=COLORS["text"]),
            hovertemplate=(
                "Cohort: <b>%{y}</b><br>"
                "Período: <b>%{x}</b><br>"
                "Retenção: <b>%{z:.1f}%</b><extra></extra>"
            ),
            colorbar=dict(
                title="Retenção (%)",
                ticksuffix="%",
                tickfont=dict(color=COLORS["text_muted"]),
                title_font=dict(color=COLORS["text_muted"]),
                bgcolor=COLORS["card"],
                bordercolor=COLORS["card_border"],
                borderwidth=1,
            ),
        )
    )
    apply_dark_theme(fig_heatmap, "Retencao por Cohort Mensal (%)", altura=520)
    fig_heatmap.update_xaxes(title_text="Meses apos a Primeira Compra", side="bottom")
    # autorange="reversed" coloca os cohorts mais antigos no topo (ordem cronológica)
    fig_heatmap.update_yaxes(title_text="Cohort (Mes de Aquisicao)", autorange="reversed")
    fig_heatmap.update_layout(margin=dict(l=80, r=80, t=60, b=60))

    # =========================================================================
    # GRÁFICO 2 — BARRAS: TAMANHO DOS COHORTS (NOVOS CLIENTES POR MÊS)
    # Mostra quantos novos clientes foram adquiridos em cada mês.
    # Picos indicam campanhas de marketing ou sazonalidade.
    # =========================================================================
    df_tamanhos = tamanhos_cohort.reset_index()
    df_tamanhos.columns = ["cohort_month", "cohort_size"]
    df_tamanhos["cohort_month"] = df_tamanhos["cohort_month"].astype(str)

    fig_tamanho = go.Figure()
    fig_tamanho.add_trace(
        go.Bar(
            x=df_tamanhos["cohort_month"],
            y=df_tamanhos["cohort_size"],
            marker=dict(
                color=df_tamanhos["cohort_size"],
                # Meses com mais novos clientes ficam mais roxos/brilhantes
                colorscale=[[0, COLORS["card_border"]], [1, COLORS["accent_purple"]]],
                showscale=False,
            ),
            hovertemplate="<b>%{x}</b><br>Novos Clientes: %{y:,}<extra></extra>",
        )
    )
    apply_dark_theme(fig_tamanho, "Novos Clientes por Mes (Tamanho do Cohort)", altura=280)
    fig_tamanho.update_yaxes(title_text="Novos Clientes")
    fig_tamanho.update_xaxes(title_text="")

    # =========================================================================
    # INSIGHTS TEXTUAIS
    # =========================================================================
    insights = []

    # Insight 1 — Taxa média de retenção no M+1 (mês seguinte à primeira compra)
    # Coluna 1 existe apenas se houver clientes com segunda compra no M+1
    if 1 in retencao.columns:
        retencao_m1 = retencao[1].mean()
        insights.append({
            "icon": "🔄",
            "label": "Retencao media M+1",
            "value": f"{retencao_m1:.2f}%",
            "color": "blue",
        })

    # Insight 2 — Mês com mais novos clientes adquiridos (maior cohort)
    idx_maior = tamanhos_cohort.idxmax()
    val_maior = tamanhos_cohort.max()
    insights.append({
        "icon": "📈",
        "label": "Mes com mais novos clientes",
        "value": f"{idx_maior} — {int(val_maior):,} clientes",
        "color": "green",
    })

    # Insight 3 — Melhor cohort de retenção no M+1 (cohort mais "fiel")
    if 1 in retencao.columns:
        retencao_m1_series = retencao[1].dropna()
        retencao_m1_series = retencao_m1_series[retencao_m1_series > 0]
        if not retencao_m1_series.empty:
            melhor_cohort = retencao_m1_series.idxmax()
            melhor_val = retencao_m1_series.max()
            insights.append({
                "icon": "🏆",
                "label": "Melhor cohort (retencao M+1)",
                "value": f"{melhor_cohort} — {melhor_val:.1f}%",
                "color": "purple",
            })

    return {
        "heatmap_html": fig_to_html(fig_heatmap),
        "size_html":    fig_to_html(fig_tamanho),
        "insights":     insights,
    }
