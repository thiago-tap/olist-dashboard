"""
Módulo de Segmentação RFM com K-Means — Aba 3 do Dashboard.

A análise RFM é uma técnica clássica de segmentação de clientes baseada em
três dimensões comportamentais:
    R - Recência   : Há quantos dias o cliente fez a última compra?
                     (valores menores = cliente mais recente = melhor)
    F - Frequência : Quantas compras o cliente realizou no período?
                     (valores maiores = cliente mais fiel = melhor)
    M - Monetário  : Quanto o cliente gastou no total?
                     (valores maiores = cliente mais valioso = melhor)

Após calcular as métricas RFM, usamos K-Means (k=4) para agrupar
automaticamente os clientes em 4 segmentos:
    Champions : Compraram recente, com frequência e gastaram muito
    Loyal     : Compraram com frequência, mas não tão recente
    At Risk   : Compraram antes mas estão inativos há muito tempo
    Lost      : Inativos há muito tempo, baixa frequência e gasto

Visualizações:
    - Scatter plot: Recência vs Receita (tamanho dos pontos = Frequência)
    - Barras: distribuição percentual dos segmentos
    - Tabela: resumo estatístico por segmento
"""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from src.chart_utils import CLUSTER_COLORS, COLORS, apply_dark_theme, fig_to_html
from src.data_loader import DataBundle


def _atribuir_labels_clusters(rfm: pd.DataFrame) -> pd.DataFrame:
    """
    Converte os IDs numéricos dos clusters K-Means em rótulos legíveis.

    O K-Means atribui IDs arbitrários (0, 1, 2, 3) que não têm significado
    por si só. Esta função analisa as características médias de cada cluster
    e atribui um nome descritivo baseado na qualidade do segmento.

    Estratégia de pontuação:
        - Recência MENOR é melhor  → usamos -rank() para inverter
        - Frequência MAIOR é melhor → +rank()
        - Monetário MAIOR é melhor  → +rank()
        O cluster com maior pontuação total = Champions.

    Parâmetros:
        rfm: DataFrame com coluna "Cluster" (IDs numéricos do K-Means)

    Retorna:
        O mesmo DataFrame com a coluna "Segment" adicionada
    """
    # Calcula a média das 3 métricas RFM para cada cluster
    resumo = rfm.groupby("Cluster")[["Recency", "Frequency", "Monetary"]].mean()

    # Score composto: penaliza alta recência, recompensa alta frequência e monetário
    resumo["score"] = (
        -resumo["Recency"].rank()    # Recência menor = melhor → sinal negativo
        + resumo["Frequency"].rank() # Frequência maior = melhor
        + resumo["Monetary"].rank()  # Monetário maior = melhor
    )

    # Ordena os clusters do melhor (Champions) para o pior (Lost)
    resumo_ordenado = resumo.sort_values("score", ascending=False)

    labels = ["Champions", "Loyal", "At Risk", "Lost"]

    # Cria dicionário: {id_cluster → nome_segmento}
    mapa_cluster_label = {
        id_cluster: labels[posicao]
        for posicao, id_cluster in enumerate(resumo_ordenado.index)
    }

    # Aplica o mapeamento ao DataFrame
    rfm["Segment"] = rfm["Cluster"].map(mapa_cluster_label)
    return rfm


def build_rfm(bundle: DataBundle) -> dict:
    """
    Executa a análise RFM completa e constrói os gráficos de segmentação.

    Etapas:
    1. Filtra pedidos entregues
    2. Calcula métricas R, F e M por cliente único
    3. Normaliza as métricas com StandardScaler (necessário para K-Means)
    4. Aplica K-Means com k=4 clusters
    5. Converte IDs numéricos em rótulos descritivos
    6. Constrói 3 visualizações

    Retorna:
        dict com as chaves:
            scatter_html : HTML do scatter plot RFM
            bar_html     : HTML do gráfico de distribuição dos segmentos
            summary_html : HTML da tabela resumo por segmento
    """
    entregues = bundle.master[bundle.master["order_status"] == "delivered"].copy()

    # Data de referência para cálculo da recência: 1 dia após o último pedido registrado.
    # Usamos uma data próxima ao final do dataset (não a data atual) para que
    # a recência reflita o comportamento dentro do período analisado.
    data_referencia = entregues["order_purchase_timestamp"].max() + pd.Timedelta(days=1)

    # =========================================================================
    # CÁLCULO DAS MÉTRICAS RFM
    # Agrupamos por customer_unique_id (não customer_id) pois o mesmo cliente
    # físico pode ter múltiplos customer_id no sistema Olist.
    #
    # Recência : (data_referencia - data_da_última_compra) em dias
    # Frequência: número de pedidos únicos do cliente
    # Monetário : soma total paga pelo cliente
    # =========================================================================
    rfm = (
        entregues
        .groupby("customer_unique_id")
        .agg(
            Recency=(
                "order_purchase_timestamp",
                lambda x: (data_referencia - x.max()).days  # Dias desde a última compra
            ),
            Frequency=("order_id", "count"),           # Total de pedidos
            Monetary=("payment_value", "sum"),          # Valor total gasto
        )
        .reset_index()
    )

    # =========================================================================
    # NORMALIZAÇÃO COM STANDARDSCALER
    # O K-Means usa distância euclidiana, portanto é sensível à escala das
    # variáveis. Sem normalização, o Monetário (valores na casa de R$ 100-5000)
    # dominaria o cálculo sobre Frequência (valores 1-10).
    # StandardScaler transforma cada coluna para média=0 e desvio padrão=1.
    # =========================================================================
    normalizador = StandardScaler()
    rfm_normalizado = normalizador.fit_transform(rfm[["Recency", "Frequency", "Monetary"]])

    # =========================================================================
    # K-MEANS CLUSTERING (k=4)
    # random_state=42 garante reprodutibilidade (os clusters serão iguais
    # toda vez que o código rodar com os mesmos dados).
    # n_init=10 roda o algoritmo 10 vezes com centroides iniciais diferentes
    # e escolhe a melhor solução (evita mínimos locais).
    # =========================================================================
    kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)
    rfm["Cluster"] = kmeans.fit_predict(rfm_normalizado)

    # Converte IDs numéricos (0,1,2,3) em rótulos descritivos
    rfm = _atribuir_labels_clusters(rfm)

    # Amostra até 8.000 pontos para o scatter (reduz o tamanho do HTML gerado)
    # O dataset completo pode ter ~90k clientes — todos os pontos tornariam
    # o gráfico lento e o arquivo HTML muito grande
    rfm_amostra = rfm.sample(n=min(8000, len(rfm)), random_state=42)

    # =========================================================================
    # GRÁFICO 1 — SCATTER PLOT: RECÊNCIA vs MONETÁRIO
    # Cada ponto representa um cliente.
    # - Eixo X: Recência (dias desde a última compra) — menor = mais ativo
    # - Eixo Y: Receita total gasta
    # - Tamanho: Frequência (clientes com mais pedidos aparecem maiores)
    # - Cor: Segmento (Champions=azul, Loyal=roxo, At Risk=laranja, Lost=vermelho)
    # =========================================================================
    fig_scatter = go.Figure()
    for segmento in ["Champions", "Loyal", "At Risk", "Lost"]:
        dados_seg = rfm_amostra[rfm_amostra["Segment"] == segmento]
        if dados_seg.empty:
            continue

        fig_scatter.add_trace(
            go.Scatter(
                x=dados_seg["Recency"],
                y=dados_seg["Monetary"],
                mode="markers",
                name=segmento,
                marker=dict(
                    # Tamanho proporcional à frequência (mín 4px, máx 20px)
                    size=np.clip(dados_seg["Frequency"] * 3, 4, 20),
                    color=CLUSTER_COLORS.get(segmento, COLORS["accent_blue"]),
                    opacity=0.65,   # Transparência para revelar sobreposições
                    line=dict(width=0),
                ),
                hovertemplate=(
                    f"<b>{segmento}</b><br>"
                    "Recência: %{x} dias<br>"
                    "Receita: R$ %{y:,.0f}<br>"
                    "Frequência: %{marker.size:.0f}<extra></extra>"
                ),
                customdata=dados_seg["Frequency"],
            )
        )

    apply_dark_theme(fig_scatter, "Segmentação RFM — Clientes por Comportamento de Compra", altura=460)
    fig_scatter.update_xaxes(title_text="Recência (dias desde a última compra)")
    fig_scatter.update_yaxes(title_text="Receita Total (R$)", tickprefix="R$ ", tickformat=",.0f")
    fig_scatter.update_layout(legend=dict(title="Segmento", orientation="v"))

    # =========================================================================
    # GRÁFICO 2 — BARRAS: DISTRIBUIÇÃO DOS SEGMENTOS
    # Mostra quantos clientes há em cada segmento e sua participação percentual.
    # =========================================================================
    contagem_seg = (
        rfm.groupby("Segment")
        .agg(
            count=("customer_unique_id", "count"),
            avg_monetary=("Monetary", "mean"),
        )
        .reset_index()
    )
    # Calcula o percentual de cada segmento sobre o total de clientes
    contagem_seg["pct"]   = contagem_seg["count"] / contagem_seg["count"].sum() * 100
    contagem_seg["color"] = contagem_seg["Segment"].map(CLUSTER_COLORS)

    # Ordena pela sequência lógica: Champions → Loyal → At Risk → Lost
    ordem_segmentos = ["Champions", "Loyal", "At Risk", "Lost"]
    contagem_seg["order"] = contagem_seg["Segment"].map(
        {s: i for i, s in enumerate(ordem_segmentos)}
    )
    contagem_seg = contagem_seg.sort_values("order")

    fig_barras = go.Figure()
    fig_barras.add_trace(
        go.Bar(
            x=contagem_seg["Segment"],
            y=contagem_seg["count"],
            marker_color=contagem_seg["color"],
            # Rótulo com o percentual acima de cada barra
            text=contagem_seg["pct"].apply(lambda p: f"{p:.1f}%"),
            textposition="outside",
            textfont=dict(color=COLORS["text_muted"]),
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Clientes: %{y:,}<br>"
                "Participação: %{text}<extra></extra>"
            ),
        )
    )
    apply_dark_theme(fig_barras, "Distribuição dos Segmentos de Clientes", altura=380)
    fig_barras.update_yaxes(title_text="Número de Clientes")
    fig_barras.update_xaxes(title_text="")

    # =========================================================================
    # GRÁFICO 3 — TABELA RESUMO POR SEGMENTO
    # Apresenta as métricas médias de cada segmento de forma tabular,
    # facilitando a comparação das características de cada grupo.
    # =========================================================================
    resumo_tabela = (
        rfm.groupby("Segment")
        .agg(
            Clientes=("customer_unique_id", "count"),
            Recencia_Media=("Recency", "mean"),
            Frequencia_Media=("Frequency", "mean"),
            Receita_Media=("Monetary", "mean"),
            Receita_Total=("Monetary", "sum"),
        )
        .reset_index()
    )

    # Formata os valores para exibição na tabela
    resumo_tabela["Recencia_Media"]  = resumo_tabela["Recencia_Media"].round(0).astype(int)
    resumo_tabela["Frequencia_Media"] = resumo_tabela["Frequencia_Media"].round(2)
    resumo_tabela["Receita_Media"]   = resumo_tabela["Receita_Media"].apply(lambda v: f"R$ {v:,.2f}")
    resumo_tabela["Receita_Total"]   = resumo_tabela["Receita_Total"].apply(lambda v: f"R$ {v:,.0f}")

    fig_tabela = go.Figure(
        data=[
            go.Table(
                header=dict(
                    values=[
                        "Segmento", "Clientes", "Recência Média (dias)",
                        "Freq. Média", "Receita Média", "Receita Total",
                    ],
                    fill_color=COLORS["card_border"],
                    font=dict(color=COLORS["text"], size=12),
                    align="left",
                    line_color=COLORS["bg"],
                ),
                cells=dict(
                    values=[
                        resumo_tabela["Segment"],
                        resumo_tabela["Clientes"].apply(lambda v: f"{v:,}"),
                        resumo_tabela["Recencia_Media"],
                        resumo_tabela["Frequencia_Media"],
                        resumo_tabela["Receita_Media"],
                        resumo_tabela["Receita_Total"],
                    ],
                    # Primeira coluna tem cor de fundo baseada na cor do segmento (15% opacidade)
                    fill_color=[
                        [
                            "rgba({},{},{},0.15)".format(
                                *[int(CLUSTER_COLORS.get(s, COLORS["card"]).lstrip("#")[i:i+2], 16)
                                  for i in (0, 2, 4)]
                            )
                            for s in resumo_tabela["Segment"]
                        ],
                        *[[COLORS["card"]] * len(resumo_tabela)] * 5,
                    ],
                    font=dict(color=COLORS["text_muted"], size=12),
                    align="left",
                    line_color=COLORS["card_border"],
                    height=36,
                ),
            )
        ]
    )
    fig_tabela.update_layout(
        paper_bgcolor=COLORS["bg"],
        margin=dict(l=0, r=0, t=40, b=0),
        height=250,
        title=dict(
            text="Resumo dos Segmentos",
            font=dict(size=15, color=COLORS["text"]),
            x=0.02,
        ),
        font=dict(family="'Inter', 'Segoe UI', sans-serif"),
    )

    return {
        "scatter_html": fig_to_html(fig_scatter),
        "bar_html":     fig_to_html(fig_barras),
        "summary_html": fig_to_html(fig_tabela),
    }
