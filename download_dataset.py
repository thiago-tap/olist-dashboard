"""
Download the Olist dataset from Kaggle using the Kaggle API directly.

Requirements:
    - A Kaggle account
    - Your Kaggle API key (username + key)

How to get your API key:
    1. Go to https://www.kaggle.com/settings
    2. Click "Create New Token" under the "API" section
    3. A file 'kaggle.json' will be downloaded with your credentials
    4. Open it and find your "username" and "key"

Usage:
    python download_dataset.py
"""

import base64
import json
import os
import zipfile

import requests

DATASET_OWNER = "olistbr"
DATASET_NAME = "brazilian-ecommerce"
OUTPUT_DIR = "data/raw"

KAGGLE_API_URL = (
    f"https://www.kaggle.com/api/v1/datasets/download/"
    f"{DATASET_OWNER}/{DATASET_NAME}"
)


def get_credentials() -> tuple[str, str]:
    """Try to load Kaggle credentials from kaggle.json or prompt the user."""
    # 1. Try local kaggle.json in project root
    local_path = "kaggle.json"
    if os.path.exists(local_path):
        with open(local_path) as f:
            creds = json.load(f)
        print(f"  Using credentials from '{local_path}'")
        return creds["username"], creds["key"]

    # 2. Try default Kaggle location (~/.kaggle/kaggle.json)
    default_path = os.path.join(os.path.expanduser("~"), ".kaggle", "kaggle.json")
    if os.path.exists(default_path):
        with open(default_path) as f:
            creds = json.load(f)
        print(f"  Using credentials from '{default_path}'")
        return creds["username"], creds["key"]

    # 3. Ask user manually
    print("\nCredenciais do Kaggle nao encontradas.")
    print("Para obter sua API key:")
    print("  1. Acesse: https://www.kaggle.com/settings")
    print("  2. Role ate 'API' e clique em 'Create New Token'")
    print("  3. Um arquivo 'kaggle.json' sera baixado com seu usuario e chave\n")

    username = input("Digite seu Kaggle username: ").strip()
    api_key = input("Digite sua Kaggle API key: ").strip()
    return username, api_key


def download_dataset(username: str, api_key: str):
    """Download and extract the Olist dataset."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Check if already downloaded
    marker = os.path.join(OUTPUT_DIR, "olist_orders_dataset.csv")
    if os.path.exists(marker):
        print(f"\n[skip] Dataset ja existe em '{OUTPUT_DIR}'. Nada a fazer.")
        return

    # Build auth header
    token = base64.b64encode(f"{username}:{api_key}".encode()).decode()
    headers = {"Authorization": f"Basic {token}"}

    print(f"\nBaixando dataset '{DATASET_OWNER}/{DATASET_NAME}'...")
    print("(~150 MB — pode demorar alguns minutos)\n")

    zip_path = os.path.join(OUTPUT_DIR, "olist.zip")

    with requests.get(KAGGLE_API_URL, headers=headers, stream=True, timeout=120) as r:
        if r.status_code == 401:
            print("[ERRO] Credenciais invalidas. Verifique seu username e API key.")
            return
        if r.status_code == 403:
            print("[ERRO] Acesso negado. Voce precisa aceitar os termos do dataset no Kaggle.")
            print(f"Acesse: https://www.kaggle.com/datasets/{DATASET_OWNER}/{DATASET_NAME}")
            return
        r.raise_for_status()

        total = int(r.headers.get("content-length", 0))
        downloaded = 0
        chunk_size = 1024 * 1024  # 1 MB

        with open(zip_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=chunk_size):
                f.write(chunk)
                downloaded += len(chunk)
                if total:
                    pct = downloaded / total * 100
                    mb = downloaded / 1024 / 1024
                    total_mb = total / 1024 / 1024
                    print(f"\r  {pct:.0f}% — {mb:.1f} / {total_mb:.1f} MB", end="", flush=True)

    print(f"\n\nExtraindo arquivos para '{OUTPUT_DIR}'...")
    with zipfile.ZipFile(zip_path, "r") as z:
        z.extractall(OUTPUT_DIR)

    os.remove(zip_path)

    csv_files = [f for f in os.listdir(OUTPUT_DIR) if f.endswith(".csv")]
    print(f"\n✓ Download concluido! {len(csv_files)} arquivos CSV extraidos:")
    for f in sorted(csv_files):
        size_kb = os.path.getsize(os.path.join(OUTPUT_DIR, f)) / 1024
        print(f"  - {f} ({size_kb:.0f} KB)")


def main():
    print("=== Download do Dataset Olist (Kaggle) ===\n")
    username, api_key = get_credentials()
    download_dataset(username, api_key)
    print("\nPronto! Execute agora: python build.py")


if __name__ == "__main__":
    main()
