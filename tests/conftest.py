"""
Fixtures compartilhadas para os testes unitários do Olist Dashboard.

Como o dataset real está no .gitignore, os testes utilizam um DataBundle
sintético com ~60 pedidos distribuídos em 2 anos, cobrindo:
- 3 estados brasileiros (SP, RJ, MG)
- 5 categorias de produto
- 4 clientes únicos com perfis RFM distintos
  (para garantir que os 4 segmentos K-Means possam ser formados)

O mock_bundle é injetado como fixture do pytest em todos os módulos de teste.
"""

import numpy as np
import pandas as pd
import pytest

from src.data_loader import DataBundle


@pytest.fixture
def mock_bundle():
    """
    Retorna um DataBundle mínimo com dados sintéticos para testes.

    Os 4 clientes têm perfis RFM propositalmente distintos para cobrir os
    4 segmentos esperados pelo K-Means:
        c0 — comprou recentemente, muitas vezes, alto valor  (Champions)
        c1 — frequente mas menos recente                     (Loyal)
        c2 — comprou há muito tempo, poucas vezes            (At Risk)
        c3 — muito tempo sem comprar, comprou 1 vez só       (Lost)
    """
    rng = np.random.default_rng(42)

    # --- Pedidos sintéticos ---
    n = 60
    datas = pd.date_range("2017-01-01", "2018-12-31", periods=n)

    # Distribui os pedidos entre os 4 clientes com perfis distintos
    # c0: 20 pedidos recentes (2018) → Champions
    # c1: 15 pedidos espalhados → Loyal
    # c2: 15 pedidos antigos (2017) → At Risk
    # c3: 10 pedidos muito antigos (início de 2017) → Lost
    customer_ids = (
        ["c0"] * 20  # Muitas compras em 2018
        + ["c1"] * 15  # Compras em 2017-2018
        + ["c2"] * 15  # Compras em 2017
        + ["c3"] * 10  # Poucas compras em 2017
    )
    # Ajusta as datas para refletir os perfis
    datas_ajustadas = pd.to_datetime(
        pd.concat([
            pd.Series(pd.date_range("2018-06-01", "2018-12-31", periods=20)),
            pd.Series(pd.date_range("2017-06-01", "2018-06-01", periods=15)),
            pd.Series(pd.date_range("2017-01-01", "2017-09-01", periods=15)),
            pd.Series(pd.date_range("2017-01-01", "2017-04-01", periods=10)),
        ]).reset_index(drop=True)
    )

    payment_values = (
        rng.uniform(200, 1000, 20).tolist()   # c0: valores altos
        + rng.uniform(100, 400, 15).tolist()  # c1: valores médios
        + rng.uniform(50, 200, 15).tolist()   # c2: valores baixos
        + rng.uniform(30, 100, 10).tolist()   # c3: valores muito baixos
    )

    order_ids = [f"o{i:03d}" for i in range(n)]

    # DataFrame mestre: base para todos os módulos de análise
    master = pd.DataFrame({
        "order_id":                  order_ids,
        "customer_unique_id":        customer_ids,
        "customer_state":            rng.choice(["SP", "RJ", "MG"], n).tolist(),
        "order_status":              ["delivered"] * 55 + ["canceled"] * 5,
        "order_purchase_timestamp":  datas_ajustadas,
        "order_delivered_customer_date": datas_ajustadas + pd.Timedelta(days=12),
        "payment_value":             payment_values,
        "review_score":              rng.choice([1.0, 2.0, 3.0, 4.0, 5.0], n).tolist(),
        "delivery_days":             rng.integers(3, 25, n).tolist(),
        "is_late":                   rng.choice([True, False], n).tolist(),
        "product_category_name_english": rng.choice(
            ["Cama Mesa Banho", "Esporte Lazer", "Beleza Saude",
             "Informatica Acessorios", "Moveis Decoracao"],
            n,
        ).tolist(),
    })

    # DataFrame de pedidos (apenas as colunas usadas diretamente)
    orders = master[["order_id", "order_status", "order_purchase_timestamp"]].copy()

    # DataFrame de pagamentos: um pagamento por pedido
    payments = pd.DataFrame({
        "order_id":       order_ids,
        "payment_type":   rng.choice(
            ["credit_card", "boleto", "voucher", "debit_card"], n
        ).tolist(),
        "payment_value":  payment_values,
    })

    # DataFrame de itens: um item por pedido, com categoria
    items = pd.DataFrame({
        "order_id":                        order_ids,
        "product_id":                      [f"p{i:03d}" for i in range(n)],
        "product_category_name_english":   master["product_category_name_english"].tolist(),
        "price":                           payment_values,
    })

    return DataBundle(
        master=master,
        orders=orders,
        payments=payments,
        items=items,
        # Os campos abaixo não são usados diretamente pelos módulos testados,
        # mas precisam existir para satisfazer o dataclass DataBundle.
        customers=pd.DataFrame(),
        products=pd.DataFrame(),
        sellers=pd.DataFrame(),
        reviews=pd.DataFrame(),
    )
