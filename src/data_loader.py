"""
Módulo de carregamento e preparação dos dados da Olist.

Responsabilidades:
- Ler os 9 arquivos CSV do dataset Olist
- Realizar todos os JOINs necessários entre as tabelas
- Tratar tipos de dados (datas, nulos, valores negativos)
- Criar colunas derivadas úteis para a análise
- Retornar um DataBundle com todos os DataFrames prontos para uso

Diagrama de relacionamento das tabelas:
    orders → customers        (via customer_id)
    orders → payments         (via order_id, agregado por soma)
    orders → reviews          (via order_id, agregado por média)
    orders → order_items      (via order_id, agregado por contagem)
             order_items → products → category_translation
"""

import os
from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class DataBundle:
    """
    Contêiner com todos os DataFrames do dataset Olist já processados.

    Atributos:
        master    : DataFrame principal com todos os dados unidos (1 linha = 1 pedido)
        orders    : Tabela bruta de pedidos
        customers : Tabela bruta de clientes
        items     : Itens de pedido com informações de produtos
        payments  : Pagamentos agregados por pedido (soma do valor)
        reviews   : Avaliações agregadas por pedido (média das notas)
        products  : Produtos com nome de categoria em inglês
        sellers   : Tabela bruta de vendedores
    """
    master: pd.DataFrame        # DataFrame mestre — base de todas as análises
    orders: pd.DataFrame        # Pedidos originais
    customers: pd.DataFrame     # Clientes originais
    items: pd.DataFrame         # Itens com informação de produto
    payments: pd.DataFrame      # Pagamentos (1 linha por pedido)
    reviews: pd.DataFrame       # Avaliações (1 linha por pedido)
    products: pd.DataFrame      # Produtos com categoria em inglês
    sellers: pd.DataFrame       # Vendedores originais


def load_data(data_dir: str = "data/raw") -> DataBundle:
    """
    Carrega todos os CSVs da Olist e produz um DataBundle completo.

    O processo segue as etapas:
    1. Leitura dos CSVs
    2. Conversão de tipos (datas)
    3. Tradução das categorias para inglês
    4. Agregação de pagamentos e avaliações por pedido
    5. JOIN de todas as tabelas no DataFrame mestre
    6. Criação de colunas derivadas (dias de entrega, atraso, etc.)
    7. Tratamento de valores ausentes

    Parâmetros:
        data_dir: Caminho da pasta com os arquivos CSV (padrão: 'data/raw')

    Retorna:
        DataBundle com todos os DataFrames prontos para análise
    """
    print(f"  Lendo CSVs de '{data_dir}'...")

    # =========================================================================
    # ETAPA 1 — LEITURA DOS ARQUIVOS CSV
    # Cada arquivo corresponde a uma tabela do banco de dados da Olist.
    # =========================================================================
    orders    = pd.read_csv(os.path.join(data_dir, "olist_orders_dataset.csv"))
    customers = pd.read_csv(os.path.join(data_dir, "olist_customers_dataset.csv"))
    order_items   = pd.read_csv(os.path.join(data_dir, "olist_order_items_dataset.csv"))
    payments_raw  = pd.read_csv(os.path.join(data_dir, "olist_order_payments_dataset.csv"))
    reviews_raw   = pd.read_csv(os.path.join(data_dir, "olist_order_reviews_dataset.csv"))
    products  = pd.read_csv(os.path.join(data_dir, "olist_products_dataset.csv"))
    sellers   = pd.read_csv(os.path.join(data_dir, "olist_sellers_dataset.csv"))

    # O arquivo de categorias pode vir com ou sem o prefixo 'olist_'
    # dependendo da origem do download (Kaggle às vezes muda o nome)
    _cat_file = "olist_product_category_name_translation.csv"
    if not os.path.exists(os.path.join(data_dir, _cat_file)):
        _cat_file = "product_category_name_translation.csv"
    category_translation = pd.read_csv(os.path.join(data_dir, _cat_file))

    # =========================================================================
    # ETAPA 2 — CONVERSÃO DE COLUNAS DE DATA
    # O pandas lê datas como texto (string). Precisamos converter para datetime
    # para calcular diferenças de tempo (ex: dias de entrega).
    # errors="coerce" transforma datas inválidas em NaT (Not a Time) em vez
    # de lançar erro.
    # =========================================================================
    colunas_data = [
        "order_purchase_timestamp",       # Data e hora da compra
        "order_approved_at",              # Data de aprovação do pagamento
        "order_delivered_carrier_date",   # Data de envio para transportadora
        "order_delivered_customer_date",  # Data de entrega ao cliente
        "order_estimated_delivery_date",  # Prazo estimado de entrega
    ]
    for coluna in colunas_data:
        orders[coluna] = pd.to_datetime(orders[coluna], errors="coerce")

    # =========================================================================
    # ETAPA 3 — PRODUTOS: TRADUÇÃO DA CATEGORIA PARA INGLÊS
    # O dataset original contém nomes de categorias em português.
    # Fazemos um LEFT JOIN com a tabela de tradução para ter os nomes em inglês,
    # que são mais padronizados e reconhecíveis internacionalmente.
    # =========================================================================
    products = products.merge(
        category_translation,
        on="product_category_name",  # Chave de junção: nome em português
        how="left",                  # LEFT JOIN: mantém todos os produtos, mesmo sem tradução
    )

    # Usamos o nome ORIGINAL em português (product_category_name) para exibição,
    # pois o dashboard é voltado ao público brasileiro.
    # str.replace("_", " ") converte "cama_mesa_banho" → "Cama Mesa Banho"
    # Reutilizamos a coluna "product_category_name_english" como coluna de exibição
    # para não precisar alterar os outros módulos que já a referenciam.
    products["product_category_name_english"] = (
        products["product_category_name"]
        .fillna("desconhecido")
        .str.replace("_", " ")
        .str.title()
    )

    # =========================================================================
    # ETAPA 4 — ITENS DE PEDIDO: ENRIQUECER COM DADOS DE PRODUTO
    # Cada pedido pode ter múltiplos itens. Fazemos JOIN dos itens com produtos
    # para ter a categoria de cada item dentro do pedido.
    # =========================================================================
    items = order_items.merge(products, on="product_id", how="left")

    # =========================================================================
    # ETAPA 5 — PAGAMENTOS: AGREGAR POR PEDIDO
    # Um mesmo pedido pode ter múltiplas formas de pagamento (ex: cartão + boleto).
    # Precisamos consolidar em UMA linha por pedido:
    # - Valor total = soma de todos os pagamentos do pedido
    # - Parcelas = máximo de parcelas usado no pedido
    # - Tipo predominante = forma de pagamento mais usada
    # =========================================================================
    payments = (
        payments_raw
        .groupby("order_id")
        .agg(
            payment_value=("payment_value", "sum"),
            payment_installments=("payment_installments", "max"),
            payment_type=("payment_type", lambda x: x.mode()[0] if len(x) > 0 else "unknown"),
        )
        .reset_index()
    )

    # =========================================================================
    # ETAPA 6 — AVALIAÇÕES: AGREGAR POR PEDIDO
    # Um pedido pode ter múltiplas avaliações (re-avaliações do cliente).
    # Usamos a média das notas. Ordenamos por data antes de agrupar para
    # garantir consistência na agregação.
    # =========================================================================
    reviews = (
        reviews_raw
        .sort_values("review_creation_date")
        .groupby("order_id")
        .agg(review_score=("review_score", "mean"))
        .reset_index()
    )
    # Arredondar para 1 casa decimal (ex: 4.333 → 4.3)
    reviews["review_score"] = reviews["review_score"].round(1)

    # =========================================================================
    # ETAPA 7 — ITENS: AGREGAR INFORMAÇÕES POR PEDIDO
    # Assim como pagamentos e avaliações, os itens precisam ser consolidados
    # em uma linha por pedido para o JOIN final.
    # =========================================================================
    items_por_pedido = (
        items
        .groupby("order_id")
        .agg(
            item_count=("order_item_id", "count"),                  # Qtd de itens
            product_category=("product_category_name_english",      # Categoria principal
                              lambda x: x.mode()[0] if len(x) > 0 else "unknown"),
            freight_value=("freight_value", "sum"),                  # Frete total
        )
        .reset_index()
    )

    # =========================================================================
    # ETAPA 8 — JOIN MESTRE: UNIR TODAS AS TABELAS
    # Construímos o DataFrame principal unindo orders com todas as outras tabelas.
    # Todos os JOINs são LEFT JOIN: garantimos que TODOS os pedidos apareçam,
    # mesmo que não tenham pagamento, avaliação ou itens registrados.
    # =========================================================================
    master = (
        orders
        .merge(customers,       on="customer_id",  how="left")  # Dados do cliente
        .merge(payments,        on="order_id",     how="left")  # Valor e tipo de pagamento
        .merge(reviews,         on="order_id",     how="left")  # Nota de avaliação
        .merge(items_por_pedido, on="order_id",    how="left")  # Categoria e itens
    )

    # =========================================================================
    # ETAPA 9 — COLUNAS DERIVADAS
    # Criamos colunas calculadas que serão usadas nas análises:
    # - delivery_days: quantos dias levou para entregar (métrica de performance)
    # - is_late: se a entrega foi após o prazo estimado (True/False)
    # - purchase_month: mês/ano da compra (para agrupamentos temporais)
    # - purchase_year: ano da compra
    # =========================================================================

    # Diferença em dias entre a entrega e a compra
    master["delivery_days"] = (
        master["order_delivered_customer_date"] - master["order_purchase_timestamp"]
    ).dt.days

    # Atraso: entrega após o prazo estimado
    master["is_late"] = (
        master["order_delivered_customer_date"] > master["order_estimated_delivery_date"]
    )

    # Período mensal para agrupamentos de séries temporais
    master["purchase_month"] = master["order_purchase_timestamp"].dt.to_period("M")
    master["purchase_year"]  = master["order_purchase_timestamp"].dt.year

    # =========================================================================
    # ETAPA 10 — TRATAMENTO DE VALORES AUSENTES (NaN)
    # - Pagamentos nulos → R$ 0 (pedidos cancelados podem não ter pagamento)
    # - Avaliações nulas → mediana das avaliações (imputação conservadora)
    # - Dias negativos → 0 (podem ocorrer por inconsistência nos dados)
    # =========================================================================
    master["payment_value"] = master["payment_value"].fillna(0)
    master["review_score"]  = master["review_score"].fillna(master["review_score"].median())
    master["delivery_days"] = master["delivery_days"].clip(lower=0)  # Garante valor mínimo 0

    # Resumo para validação dos dados carregados
    contagem_status = master["order_status"].value_counts().to_dict()
    print(f"  Dataset mestre: {len(master):,} linhas | Status: {contagem_status}")

    return DataBundle(
        master=master,
        orders=orders,
        customers=customers,
        items=items,
        payments=payments,
        reviews=reviews,
        products=products,
        sellers=sellers,
    )
