# Makefile — Olist E-Commerce Dashboard
# Atalhos para as operações mais comuns do projeto.
#
# Uso:
#   make build    — Gera o dashboard (output/index.html)
#   make test     — Roda os testes unitários com pytest
#   make download — Baixa o GeoJSON e o dataset da Olist
#   make clean    — Remove arquivos de cache Python (__pycache__)

.PHONY: build test download clean

build:
	python build.py

test:
	pytest tests/ -v --tb=short

download:
	python download_assets.py
	python download_dataset.py

clean:
	python -c "import shutil, pathlib; [shutil.rmtree(p) for p in pathlib.Path('.').rglob('__pycache__') if p.exists()]"
