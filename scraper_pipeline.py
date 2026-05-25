import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

import asyncio
import json
import os
from playwright.async_api import async_playwright

# Esta lista vai guardar os dados que capturarmos da rede
dados_extraidos = []

# --- 1. FUNÇÃO DE INTERCEPTAÇÃO DE REDE ---
async def capturar_resposta(response):
    """
    Esta função "escuta" tudo que passa na rede. Se encontrar a URL que queremos,
    ela captura os dados antes mesmo de aparecerem na tela.
    """
    # Filtramos apenas as respostas que vêm da API alvo e que tiveram sucesso (Status 200)
    if "dummyjson.com/products" in response.url and response.status == 200:
        try:
            # Capturamos o pacote de rede e convertemos para JSON
            dados_brutos = await response.json()
            print("✅ Dados interceptados diretamente da rede com sucesso!")

            # --- 2. LIMPEZA E ESTRUTURAÇÃO ---
            # Vamos pegar apenas os campos que nos interessam e ignorar o lixo
            for item in dados_brutos.get("products", []):
                dado_limpo = {
                    "id": item.get("id"),
                    "titulo": item.get("title"),
                    "descricao": item.get("description"),
                    "preco": item.get("price"),
                    "categoria": item.get("category")
                }
                # Guardamos o dado limpo na nossa lista principal
                dados_extraidos.append(dado_limpo)
        except Exception as e:
            print(f"⚠️ Erro ao tentar ler os dados da rede: {e}")

# --- 3. EXPORTAÇÃO DOS DADOS ---
def salvar_dados(dados):
    """
    Pega os dados da memória e salva em arquivos reais no seu computador.
    """
    if not dados:
        print("⚠️ Nenhum dado foi capturado para salvar.")
        return

    print("💾 Estruturando e salvando os arquivos...")
    
    # Cria uma pasta organizadinha para o nosso portfólio
    pasta_destino = "dados_processados"
    os.makedirs(pasta_destino, exist_ok=True)

    # Exportando em JSON
    caminho_json = os.path.join(pasta_destino, "dados_estruturados.json")
    with open(caminho_json, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=4)
    print(f"📄 Arquivo JSON salvo em: {caminho_json}")

    # Exportando em Markdown (O formato preferido para RAG/NotebookLM)
    caminho_md = os.path.join(pasta_destino, "conhecimento_para_ia.md")
    with open(caminho_md, "w", encoding="utf-8") as f:
        f.write("# Catálogo de Dados Extraídos\n\n")
        f.write("Este documento contém dados estruturados prontos para alimentar modelos de IA.\n\n")
        
        for item in dados:
            f.write(f"## {item['titulo']}\n")
            f.write(f"- **ID:** {item['id']}\n")
            f.write(f"- **Categoria:** {item['categoria']}\n")
            f.write(f"- **Preço:** US$ {item['preco']}\n")
            f.write(f"- **Descrição:** {item['descricao']}\n\n")
            f.write("---\n") # Linha divisória
    print(f"📄 Arquivo Markdown salvo em: {caminho_md}")

# --- 4. MOTOR PRINCIPAL DO PLAYWRIGHT ---
async def main():
    print("🚀 Ligando os motores do nosso robô...")
    
    async with async_playwright() as p:
        # Iniciamos o navegador. headless=False permite que você veja a janela abrindo!
        # Se quiser que rode escondido, mude para headless=True
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()

        # O SEGREDO: Mandamos o navegador avisar a função 'capturar_resposta' toda 
        # vez que uma resposta de rede chegar. Fazemos isso ANTES de navegar.
        page.on("response", capturar_resposta)

        print("🌐 Navegando para o site alvo...")
        await page.goto("https://dummyjson.com/products")

        # Esperamos 3 segundos para garantir que a rede terminou de baixar tudo
        await page.wait_for_timeout(3000)

        # Fechamos o navegador, a missão na web acabou
        await browser.close()
        print("🛑 Navegador fechado.")

        # Chamamos a função para salvar a nossa lista no disco
        salvar_dados(dados_extraidos)

# Ponto de entrada do script em Python
if __name__ == "__main__":
    asyncio.run(main())
