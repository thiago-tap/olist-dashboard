"""
Utilitários compartilhados de gráficos e configuração do tema escuro (dark mode).

Este módulo centraliza:
- A paleta de cores do tema escuro usada em todos os gráficos
- A função de aplicação do tema, garantindo visual consistente no dashboard
- Funções auxiliares de exportação e formatação de valores
"""

import plotly.graph_objects as go

# =============================================================================
# PALETA DE CORES DO TEMA ESCURO
# Todas as cores são definidas aqui para facilitar manutenção e consistência.
# Qualquer alteração de cor reflete automaticamente em todos os gráficos.
# =============================================================================

COLORS = {
    # Cores de fundo e estrutura
    "bg": "#0f1117",          # Fundo principal da página
    "card": "#1c1f26",        # Fundo dos cards e gráficos
    "card_border": "#2d3748", # Bordas e linhas de grade

    # Cores de destaque (acentos)
    "accent_blue": "#00d4ff",   # Azul ciano — cor principal de destaque
    "accent_purple": "#7c3aed", # Roxo — cor secundária de destaque
    "accent_green": "#10b981",  # Verde — indica resultados positivos
    "accent_orange": "#f59e0b", # Laranja — indica alertas ou pontos médios
    "accent_red": "#ef4444",    # Vermelho — indica riscos ou resultados negativos

    # Cores de texto
    "text": "#e2e8f0",       # Texto principal (claro)
    "text_muted": "#94a3b8", # Texto secundário / labels de eixos

    # Grade dos gráficos
    "grid": "#2d3748",       # Linhas de grade (discreta)
}

# Cores específicas para os segmentos RFM (Recência, Frequência, Monetário)
# Cada segmento tem uma cor intuitiva: Champions=azul brilhante, Lost=vermelho
CLUSTER_COLORS = {
    "Champions": "#00d4ff",  # Melhores clientes — azul vibrante
    "Loyal": "#7c3aed",      # Clientes fiéis — roxo
    "At Risk": "#f59e0b",    # Em risco de abandono — laranja (alerta)
    "Lost": "#ef4444",       # Clientes perdidos — vermelho
}

# Escalas de cores sequenciais para mapas e heatmaps
# Gradiente do fundo escuro (neutro) até o azul brilhante (destaque)
SEQUENTIAL_BLUE = ["#1c1f26", "#0c4a6e", "#0369a1", "#0ea5e9", "#00d4ff"]

# Gradiente do fundo escuro até o roxo (usado em gráficos de categorias)
SEQUENTIAL_PURPLE = ["#1c1f26", "#4c1d95", "#6d28d9", "#8b5cf6", "#a78bfa"]


def apply_dark_theme(fig: go.Figure, titulo: str = "", altura: int = 420) -> go.Figure:
    """
    Aplica o tema escuro padrão a uma figura Plotly.

    Esta função garante que todos os gráficos do dashboard tenham aparência
    consistente: fundo escuro, fontes claras, grade discreta e margens uniformes.

    Parâmetros:
        fig    : Figura Plotly a ser estilizada
        titulo : Título exibido no topo do gráfico
        altura : Altura do gráfico em pixels (padrão: 420)

    Retorna:
        A mesma figura com o tema aplicado (modificação in-place + retorno)
    """
    # Configuração geral do layout: fundo, fonte e título
    fig.update_layout(
        template="plotly_dark",           # Template base do Plotly para modo escuro
        paper_bgcolor=COLORS["bg"],        # Cor de fundo externa ao gráfico
        plot_bgcolor=COLORS["card"],       # Cor de fundo interno (área do gráfico)
        font=dict(
            color=COLORS["text"],
            family="'Inter', 'Segoe UI', sans-serif",
            size=12,
        ),
        title=dict(
            text=titulo,
            font=dict(size=15, color=COLORS["text"]),
            x=0.02,          # Alinhado à esquerda
            xanchor="left",
        ),
        margin=dict(l=50, r=30, t=50, b=50),  # Margens: esquerda, direita, topo, base
        height=altura,
        # Configuração da legenda com fundo semi-transparente
        legend=dict(
            bgcolor="rgba(28, 31, 38, 0.8)",
            bordercolor=COLORS["card_border"],
            borderwidth=1,
        ),
        # Barra de cores (para mapas e heatmaps)
        coloraxis_colorbar=dict(
            tickfont=dict(color=COLORS["text_muted"]),
            title_font=dict(color=COLORS["text_muted"]),
        ),
    )

    # Estilo dos eixos X: grade discreta, sem linha zero, texto em cinza
    fig.update_xaxes(
        gridcolor=COLORS["grid"],
        linecolor=COLORS["card_border"],
        tickfont=dict(color=COLORS["text_muted"]),
        title_font=dict(color=COLORS["text_muted"]),
        zeroline=False,
    )

    # Estilo dos eixos Y: mesma configuração do eixo X
    fig.update_yaxes(
        gridcolor=COLORS["grid"],
        linecolor=COLORS["card_border"],
        tickfont=dict(color=COLORS["text_muted"]),
        title_font=dict(color=COLORS["text_muted"]),
        zeroline=False,
    )

    return fig


def fig_to_html(fig: go.Figure) -> str:
    """
    Exporta uma figura Plotly como trecho HTML (sem HTML completo e sem Plotly.js).

    O Plotly.js é carregado UMA vez no template HTML principal (via CDN),
    portanto cada gráfico exporta apenas o <div> e os dados JSON, sem duplicar
    a biblioteca. Isso mantém o arquivo final pequeno e eficiente.

    Parâmetros:
        fig: Figura Plotly a ser exportada

    Retorna:
        String HTML com o gráfico interativo (div + script de dados)
    """
    return fig.to_html(
        full_html=False,         # Apenas o fragmento, não o documento completo
        include_plotlyjs=False,  # Plotly.js já está no template, não incluir aqui
        config={
            "displayModeBar": True,    # Exibe a barra de ferramentas do Plotly
            "displaylogo": False,      # Remove o logo Plotly da barra
            "responsive": True,        # Gráfico se adapta ao tamanho da tela
        },
    )


def format_currency(valor: float) -> str:
    """
    Formata um número como moeda Brasileira (Real).

    Usa sufixos M (milhão) e K (mil) para valores grandes,
    tornando os KPIs mais legíveis no dashboard.

    Exemplos:
        1_500_000 → "R$ 1.5M"
        45_000    → "R$ 45.0K"
        999       → "R$ 999,00"
    """
    if valor >= 1_000_000:
        return f"R$ {valor / 1_000_000:.1f}M"
    if valor >= 1_000:
        return f"R$ {valor / 1_000:.1f}K"
    return f"R$ {valor:,.2f}"


def format_number(valor: float) -> str:
    """
    Formata um número inteiro grande com sufixos K/M para melhor legibilidade.

    Exemplos:
        96_000 → "96.0K"
        1_200  → "1.2K"
        500    → "500"
    """
    if valor >= 1_000_000:
        return f"{valor / 1_000_000:.1f}M"
    if valor >= 1_000:
        return f"{valor / 1_000:.1f}K"
    return f"{valor:,.0f}"


def make_year_buttons(labels: list) -> dict:
    """
    Cria um dicionário `updatemenus` padronizado para filtro de ano nos gráficos.

    Recebe uma lista de rótulos (ex: ["Todos", "2016", "2017", "2018"]) e retorna
    um dict compatível com `fig.update_layout(updatemenus=[...])` do Plotly.

    Cada botão ativa apenas o trace correspondente ao seu índice, ocultando os demais.
    O resultado são botões estilizados no tema escuro, posicionados acima do gráfico.

    Parâmetros:
        labels: Lista de rótulos dos botões (um rótulo por trace na figura)

    Retorna:
        dict de configuração do updatemenus para uso em update_layout()
    """
    n = len(labels)
    buttons = []
    for i, label in enumerate(labels):
        # Cada botão torna apenas o trace de índice `i` visível
        visible = [j == i for j in range(n)]
        buttons.append(dict(
            label=label,
            method="update",
            args=[{"visible": visible}],
        ))
    return dict(
        buttons=buttons,
        direction="right",    # Botões lado a lado (horizontal)
        showactive=True,      # Destaca o botão ativo
        x=0.0,                # Posição horizontal (alinhado à esquerda)
        y=1.15,               # Posição vertical (acima do título)
        xanchor="left",
        active=0,             # Primeiro botão ("Todos") ativo por padrão
        bgcolor=COLORS["card"],
        bordercolor=COLORS["card_border"],
        font=dict(color=COLORS["text"], size=11),
    )
