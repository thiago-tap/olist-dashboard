"""
Script principal de geração do Dashboard Olist E-Commerce.

Este script orquestra todo o pipeline de construção do dashboard:
    1. Valida que os arquivos de dados existem
    2. Carrega e processa os dados da Olist (via data_loader.py)
    3. Chama cada módulo de análise para gerar os gráficos
    4. Renderiza o template HTML com todos os gráficos
    5. Salva o arquivo output/index.html pronto para deploy

O arquivo gerado é um HTML estático e autocontido — pode ser aberto
diretamente no browser ou hospedado em qualquer servidor estático
(como o Cloudflare Pages).

Uso:
    python build.py
    python build.py --data-dir caminho/para/csvs
    python build.py --output minha/pasta/index.html
"""

import argparse
import os
import sys
import time


def main():
    # =========================================================================
    # CONFIGURAÇÃO DE ARGUMENTOS DE LINHA DE COMANDO
    # Permite personalizar os caminhos sem editar o código.
    # =========================================================================
    parser = argparse.ArgumentParser(
        description="Gera o dashboard HTML do Olist E-Commerce."
    )
    parser.add_argument(
        "--data-dir",
        default="data/raw",
        help="Pasta com os arquivos CSV da Olist (padrão: data/raw)"
    )
    parser.add_argument(
        "--output",
        default="output/index.html",
        help="Caminho do arquivo HTML gerado (padrão: output/index.html)"
    )
    parser.add_argument(
        "--geojson",
        default="assets/brazil-states.geojson",
        help="Caminho do GeoJSON dos estados brasileiros"
    )
    args = parser.parse_args()

    inicio = time.time()

    # =========================================================================
    # VALIDAÇÃO DOS ARQUIVOS DE ENTRADA
    # Verifica se todos os CSVs necessários existem antes de iniciar.
    # Falhar cedo com mensagem clara é melhor do que errar no meio do processo.
    # =========================================================================
    if not os.path.isdir(args.data_dir):
        print(f"\n[ERRO] Pasta de dados nao encontrada: '{args.data_dir}'")
        print("Baixe o dataset da Olist no Kaggle e coloque os CSVs nessa pasta.")
        print("Link: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce")
        print("Ou execute: python download_dataset.py")
        sys.exit(1)

    # Lista dos arquivos obrigatórios
    arquivos_obrigatorios = [
        "olist_orders_dataset.csv",
        "olist_order_items_dataset.csv",
        "olist_order_payments_dataset.csv",
        "olist_order_reviews_dataset.csv",
        "olist_customers_dataset.csv",
        "olist_products_dataset.csv",
        "olist_sellers_dataset.csv",
    ]

    # Arquivo de tradução de categorias pode ter dois nomes possíveis
    cat_v1 = os.path.join(args.data_dir, "olist_product_category_name_translation.csv")
    cat_v2 = os.path.join(args.data_dir, "product_category_name_translation.csv")
    if not os.path.exists(cat_v1) and not os.path.exists(cat_v2):
        arquivos_obrigatorios.append("product_category_name_translation.csv")

    # Identifica arquivos ausentes e exibe mensagem de erro detalhada
    ausentes = [
        f for f in arquivos_obrigatorios
        if not os.path.exists(os.path.join(args.data_dir, f))
    ]
    if ausentes:
        print(f"\n[ERRO] Arquivos ausentes em '{args.data_dir}':")
        for f in ausentes:
            print(f"  - {f}")
        sys.exit(1)

    # Valida a existência do GeoJSON (necessário para o mapa coroplético)
    if not os.path.exists(args.geojson):
        print(f"\n[ERRO] GeoJSON nao encontrado: '{args.geojson}'")
        print("Execute: python download_assets.py")
        sys.exit(1)

    # =========================================================================
    # PIPELINE DE CONSTRUÇÃO DO DASHBOARD
    # Cada etapa chama um módulo especializado e coleta o HTML dos gráficos.
    # As importações são feitas aqui (dentro da função) para que erros de
    # dependência apareçam APÓS a validação dos arquivos.
    # =========================================================================

    # --- Etapa 1: Carregamento e processamento dos dados ---
    print("\n[1/6] Carregando e processando os dados...")
    from src.data_loader import load_data
    bundle = load_data(args.data_dir)

    # --- Etapa 2: KPIs e visão geral (Aba 1) ---
    print("[2/6] Construindo KPIs e graficos de visao geral (Aba 1)...")
    from src.kpis import build_kpis
    aba1 = build_kpis(bundle)

    # --- Etapa 3: Mapa geográfico (Aba 2) ---
    print("[3/6] Construindo mapa geografico do Brasil (Aba 2)...")
    from src.geo_map import build_geo_map
    aba2 = build_geo_map(bundle, args.geojson)

    # --- Etapa 4: Segmentação RFM com K-Means (Aba 3) ---
    print("[4/6] Construindo segmentacao RFM com K-Means (Aba 3)...")
    from src.rfm import build_rfm
    aba3 = build_rfm(bundle)

    # --- Etapa 5: Análise de cohort (Aba 4) ---
    print("[5/6] Construindo analise de cohort mensal (Aba 4)...")
    from src.cohort import build_cohort
    aba4 = build_cohort(bundle)

    # --- Etapa 6: Categorias e entrega (Aba 5) ---
    print("[6/6] Construindo analise de categorias e entrega (Aba 5)...")
    from src.categories import build_categories
    aba5 = build_categories(bundle)

    # =========================================================================
    # RENDERIZAÇÃO DO TEMPLATE HTML
    # O Jinja2 lê o template templates/dashboard.html.j2 e substitui as
    # variáveis ({{ kpi_total_revenue }}, {{ chart_revenue | safe }}, etc.)
    # pelos valores calculados nas etapas anteriores.
    #
    # autoescape=False é necessário porque os gráficos Plotly contêm HTML
    # e JavaScript que não devem ser escapados pelo Jinja2.
    # Usamos markupsafe.Markup() para marcar explicitamente o HTML dos
    # gráficos como seguro (sem isso, o Jinja2 escaparia as tags HTML).
    # =========================================================================
    print("\nRenderizando template HTML...")
    from jinja2 import Environment, FileSystemLoader
    from markupsafe import Markup

    env = Environment(loader=FileSystemLoader("templates"), autoescape=False)
    template = env.get_template("dashboard.html.j2")

    kpis = aba1["kpis"]

    html = template.render(
        # ── Valores dos KPIs (texto simples, sem HTML) ─────────────────────
        kpi_total_revenue  = kpis["total_revenue"],
        kpi_total_orders   = kpis["total_orders"],
        kpi_avg_order      = kpis["avg_order_value"],
        kpi_avg_review     = kpis["avg_review"],
        kpi_on_time_rate   = kpis["on_time_rate"],
        kpi_avg_delivery   = kpis["avg_delivery_days"],

        # ── Gráficos da Aba 1 (HTML do Plotly — deve ser marcado como seguro) ─
        chart_revenue  = Markup(aba1["revenue_html"]),
        chart_orders   = Markup(aba1["orders_html"]),
        chart_payments = Markup(aba1["payment_types_html"]),

        # ── Gráficos da Aba 2 ──────────────────────────────────────────────
        chart_choropleth  = Markup(aba2["choropleth_html"]),
        chart_top_states  = Markup(aba2["top_states_html"]),

        # ── Gráficos da Aba 3 ──────────────────────────────────────────────
        chart_rfm_scatter = Markup(aba3["scatter_html"]),
        chart_rfm_bar     = Markup(aba3["bar_html"]),
        chart_rfm_summary = Markup(aba3["summary_html"]),

        # ── Gráficos da Aba 4 ──────────────────────────────────────────────
        chart_cohort_heatmap = Markup(aba4["heatmap_html"]),
        chart_cohort_size    = Markup(aba4["size_html"]),

        # ── Gráficos da Aba 5 ──────────────────────────────────────────────
        chart_top_categories = Markup(aba5["top_categories_html"]),
        chart_delivery_box   = Markup(aba5["delivery_box_html"]),
        chart_review_dist    = Markup(aba5["review_dist_html"]),
        chart_monthly_cats   = Markup(aba5["monthly_category_html"]),

        # ── Insights textuais por aba (listas de dicts) ────────────────────
        # Cada insight tem: icon, label, value, color
        # Renderizados como cards de destaque no topo de cada aba
        insights_tab1 = aba1["insights"],
        insights_tab2 = aba2["insights"],
        insights_tab3 = aba3["insights"],
        insights_tab4 = aba4["insights"],
        insights_tab5 = aba5["insights"],
    )

    # =========================================================================
    # SALVAMENTO DO ARQUIVO DE SAÍDA
    # Cria a pasta output/ se não existir e salva o HTML gerado.
    # O arquivo usa encoding UTF-8 para suportar caracteres especiais do
    # português (ã, ç, é, etc.).
    # =========================================================================
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(html)

    # Informações finais do build
    tamanho_kb = os.path.getsize(args.output) / 1024
    tempo_total = time.time() - inicio

    print(f"\n[OK] Dashboard gerado com sucesso: {args.output}")
    print(f"     Tamanho: {tamanho_kb:.0f} KB")
    print(f"     Tempo de build: {tempo_total:.1f}s")
    print(f"\nAbra no browser: file:///{os.path.abspath(args.output)}")


if __name__ == "__main__":
    main()
