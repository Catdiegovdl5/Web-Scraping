# Pipeline-Autônomo-de-Extração-e-Estruturação-de-Dados-Web-Scraping

Este projeto consiste em um pipeline de extração de dados usando interceptação de rede com Playwright em Python. Ele contorna bloqueios capturando o tráfego de rede e salva os dados limpos em formatos JSON e Markdown, prontos para modelos de IA/RAG e outras integrações.

## Tecnologias Utilizadas
- Python
- Playwright (async)
- JSON e Markdown para persistência dos dados

## Como usar
1. Instale as dependências: `pip install playwright`
2. Instale os navegadores do Playwright: `playwright install`
3. Rode o script: `python scraper_pipeline.py`
