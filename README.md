# Olist E-Commerce Dashboard

Dashboard interativo de análise do e-commerce brasileiro usando o dataset público da [Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).

## Visão Geral

Dashboard com 5 abas de análise:

| Aba | Análise |
|-----|---------|
| KPIs Gerais | Receita total, pedidos, ticket médio, avaliação + timelines |
| Mapa Geográfico | Choropleth interativo com receita por estado brasileiro |
| Segmentação RFM | Clustering K-Means de clientes (Champions, Loyal, At Risk, Lost) |
| Análise de Cohort | Heatmap de retenção mensal por cohort |
| Categorias & Entrega | Top 15 categorias + correlação entrega vs satisfação |

## Stack

- **Python** — processamento e análise de dados
- **pandas / numpy** — manipulação de dados
- **Plotly** — visualizações interativas
- **scikit-learn** — K-Means clustering
- **Jinja2** — template HTML
- **Cloudflare Pages** — hospedagem estática

## Como Executar

### 1. Instalar dependências

```bash
pip install -r requirements.txt
```

### 2. Baixar o dataset

Acesse [Kaggle - Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) e coloque os 9 CSVs em `data/raw/`.

Arquivos necessários:
- `olist_orders_dataset.csv`
- `olist_order_items_dataset.csv`
- `olist_order_payments_dataset.csv`
- `olist_order_reviews_dataset.csv`
- `olist_customers_dataset.csv`
- `olist_products_dataset.csv`
- `olist_sellers_dataset.csv`
- `olist_product_category_name_translation.csv`
- `olist_geolocation_dataset.csv`

### 3. Gerar o dashboard

```bash
python build.py
```

O arquivo `output/index.html` será gerado. Abra no browser para visualizar.

## Deploy no Cloudflare Pages

1. Faça push do repositório para o GitHub (incluindo `output/index.html`)
2. No Cloudflare Pages: conecte o repositório GitHub
3. Configure:
   - **Build command**: (vazio)
   - **Build output directory**: `output`

O dashboard estará disponível na URL fornecida pelo Cloudflare Pages.

## Dataset

- **Fonte**: [Olist Store](https://olist.com/) via Kaggle
- **Período**: 2016–2018
- **Volume**: ~100k pedidos, ~100k clientes
- **Licença**: CC BY-NC-SA 4.0
