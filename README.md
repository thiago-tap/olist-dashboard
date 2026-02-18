# Olist E-Commerce Dashboard

> Dashboard interativo de análise do e-commerce brasileiro com dados reais da Olist (2016–2018).

**Demo ao vivo:** [olist.catiteo.com](https://olist.catiteo.com/)

---

## Sobre o Projeto

Análise completa de ~100 mil pedidos do marketplace Olist usando Python e Plotly.
O dashboard explora KPIs de negócio, distribuição geográfica, segmentação de clientes
com Machine Learning e análise de retenção por cohort.

## Abas do Dashboard

| Aba | O que mostra |
|-----|-------------|
| **KPIs Gerais** | Receita, pedidos, ticket médio, avaliação, prazo de entrega e formas de pagamento |
| **Mapa Geográfico** | Mapa coroplético interativo com receita por estado brasileiro |
| **Segmentação RFM** | Clusterização K-Means (k=4): Champions, Loyal, At Risk, Lost |
| **Análise de Cohort** | Heatmap de retenção mensal — quanto os clientes voltam a comprar |
| **Categorias & Entrega** | Top 15 categorias, impacto do prazo de entrega na avaliação |

## Stack Tecnológica

| Tecnologia | Uso |
|-----------|-----|
| **Python 3.12** | Linguagem principal |
| **pandas / numpy** | Processamento e transformação dos dados |
| **Plotly** | Visualizações interativas (gráficos, mapas, heatmaps) |
| **scikit-learn** | K-Means clustering para segmentação RFM |
| **Jinja2** | Template engine para geração do HTML final |

## Como Executar Localmente

```bash
# 1. Instalar dependências
pip install -r requirements.txt

# 2. Baixar o GeoJSON dos estados brasileiros
python download_assets.py

# 3. Baixar o dataset da Olist (requer conta no Kaggle)
python download_dataset.py

# 4. Gerar o dashboard
python build.py
```

O arquivo `output/index.html` será gerado. Abra no browser para visualizar.

> O dataset pode ser baixado manualmente em:
> [kaggle.com/datasets/olistbr/brazilian-ecommerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

## Dataset

- **Fonte**: [Olist Store](https://olist.com/) via Kaggle
- **Período**: 2016–2018
- **Volume**: ~100k pedidos · ~100k clientes · 9 tabelas relacionais
- **Licença**: CC BY-NC-SA 4.0
