import asyncio
import requests
import re
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright
import urllib.parse

# ==========================================
# CONFIGURAÇÕES DO SISTEMA E TELEGRAM
# ==========================================
TELEGRAM_TOKEN = "8889100462:AAFAv7tVHPK2PgoLNRlpeSxlYz2l8YmYhM0"
CHAT_ID = "1501131002" # Seu Chat ID inserido com sucesso!

# 1. Suas Hard Skills (O motor de busca)
TERMOS_STACK = [
    "python", "dados", "automação", "ia", "playwright", "meta ads", 
    "gtm", "ga4", "tracking", "n8n", "scraping", "growth", "machine learning", "api"
]

# 2. LISTA NEGRA (Mantém a qualidade do funil limpando lixo e inglês fluente)
TERMOS_PROIBIDOS = [
    "vendas", "compras", "atendente", "telemarketing", "balcão", "call center", "mecânico",
    "fluent english", "advanced english", "inglês fluente", "inglês avançado", "bilingual", "bilingue", "bilíngue", "suporte técnico"
]

def enviar_telegram(vaga, plataforma):
    mensagem = (
        f"🎯 **VAGA MATCH PERFEITO (FULL STACK)** 🎯\n\n"
        f"🌐 **Origem:** {plataforma}\n"
        f"🏢 **Empresa:** {vaga.get('empresa')}\n"
        f"💼 **Cargo:** {vaga.get('titulo')}\n"
        f"🔗 **Link:** {vaga.get('link')}\n\n"
        f"🛠️ **Match Técnico:** {', '.join(vaga.get('stack_encontrada', []))}\n"
    )

    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": mensagem, "parse_mode": "Markdown"}
    try:
        requests.post(url, json=payload, timeout=5)
        print(f"[+] 📱 Telegram: {vaga.get('titulo')}")
    except Exception as e:
        print(f"[!] Erro no Telegram: {e}")

# --- FUNÇÃO DE VALIDAÇÃO INTELIGENTE (SEM LIMITE DE NÍVEL) ---
def validar_vaga(titulo, texto_completo):
    """Filtra lixo e exige match com a Stack, sem se importar se é Jr, Pleno ou Sênior."""
    texto = texto_completo.lower()
    
    # Catraca 1: Lista Negra (Inglês fluente e cargos ruins)
    if any(proibido in texto for proibido in TERMOS_PROIBIDOS):
        return False

    # Catraca 2: Stack Técnica (Obrigatório ter pelo menos 1 skill da sua lista)
    stack_encontrada = []
    for tech in TERMOS_STACK:
        padrao = r'\b' + re.escape(tech) + r'\b'
        if re.search(padrao, texto):
            stack_encontrada.append(tech)
            
    if stack_encontrada:
        return stack_encontrada
    return False

# ==========================================
# 1. MÓDULO API GUPY
# ==========================================
def raspar_gupy_api():
    print("\n[*] 🟢 Gupy (API): Varrendo o mercado aberto...")
    vagas_validadas = []
    url_api = "https://portal.api.gupy.io/api/v1/jobs"
    
    # Buscamos diretamente pelas suas habilidades macro
    consultas = ["growth", "python", "automação", "dados", "n8n"]
    
    for query in consultas:
        try:
            resposta = requests.get(url_api, params={"jobName": query, "limit": 20}, timeout=10)
            for vaga in resposta.json().get("data", []):
                titulo = vaga.get("name", "Sem Título")
                empresa = vaga.get("careerPageName", "Confidencial")
                texto_completo = f"{titulo} {vaga.get('description', '')}"
                
                stack_match = validar_vaga(titulo, texto_completo)
                
                # Para evitar duplicatas caso a vaga apareça em mais de uma busca
                if stack_match and not any(v['link'] == vaga.get("jobUrl") for v in vagas_validadas):
                    print(f"    ✅ APROVADA (Gupy): {titulo} na {empresa}")
                    vagas_validadas.append({
                        "titulo": titulo, "empresa": empresa, "stack_encontrada": stack_match, "link": vaga.get("jobUrl", "")
                    })
        except Exception as e:
            print(f"[-] Erro na Gupy com query '{query}': {e}")
            
    return vagas_validadas

# ==========================================
# 2. MÓDULOS WEB (REMOTAR E LINKEDIN)
# ==========================================
async def raspar_remotar(page):
    print("\n[*] 🟣 Remotar: Iniciando varredura em vagas remotas...")
    vagas_validadas = []
    
    # Pesquisa duas frentes principais de Remoto: Dados e Python
    urls_remotar = ["https://remotar.com.br/search/jobs?q=python", "https://remotar.com.br/search/jobs?q=dados"]
    
    for url in urls_remotar:
        try:
            await page.goto(url, timeout=20000)
            await page.wait_for_timeout(4000)
            soup = BeautifulSoup(await page.content(), "html.parser")
            
            for card in soup.find_all("a", href=re.compile(r'/job/')):
                titulo = card.find("h2").text.strip() if card.find("h2") else "Sem Título"
                
                stack_match = validar_vaga(titulo, card.text)
                if stack_match and not any(v['titulo'] == titulo for v in vagas_validadas):
                    print(f"    ✅ APROVADA (Remotar): {titulo}")
                    vagas_validadas.append({
                        "titulo": titulo, "empresa": "Via Remotar", "stack_encontrada": stack_match, "link": f"https://remotar.com.br{card.get('href')}"
                    })
        except Exception as e: 
            print(f"[-] Erro Remotar na URL {url}: {e}")
            
    return vagas_validadas

async def raspar_linkedin(page):
    print("\n[*] 🔵 LinkedIn: Iniciando varredura ampla (Sênior/Pleno/Consultor)...")
    vagas_validadas = []
    try:
        # Busca brutal: qualquer vaga no Brasil de Python, Growth, Automação ou Dados nas últimas 24h
        query = urllib.parse.quote("python OR dados OR growth OR automação OR n8n")
        url_linkedin = f"https://br.linkedin.com/jobs/search?keywords={query}&location=Brasil&f_TPR=r86400"
        
        await page.goto(url_linkedin, timeout=20000)
        await page.wait_for_timeout(5000) 
        soup = BeautifulSoup(await page.content(), "html.parser")
        
        for card in soup.find_all("div", class_="base-card"):
            titulo_tag = card.find("h3", class_="base-search-card__title")
            titulo = titulo_tag.text.strip() if titulo_tag else ""
            empresa = card.find("h4", class_="base-search-card__subtitle").text.strip() if card.find("h4", class_="base-search-card__subtitle") else "Confidencial"
            
            stack_match = validar_vaga(titulo, card.text)
            if stack_match:
                print(f"    ✅ APROVADA (LinkedIn): {titulo}")
                link_tag = card.find("a", class_="base-card__full-link")
                vagas_validadas.append({
                    "titulo": titulo, "empresa": empresa, "stack_encontrada": stack_match, "link": link_tag.get("href") if link_tag else url_linkedin
                })
    except Exception as e: print(f"[-] Erro LinkedIn: {e}")
    return vagas_validadas

# ==========================================
# MOTOR PRINCIPAL
# ==========================================
async def main():
    print("🚀 Iniciando Motor Híbrido v6.0 (Modo Caça Grossa - Sem limite de senioridade)...")
    
    vagas_gupy = raspar_gupy_api()
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
        context = await browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        page = await context.new_page()

        vagas_remotar = await raspar_remotar(page)
        vagas_in = await raspar_linkedin(page)
        await browser.close()
        
    print("\n🛑 Varreduras finalizadas. Processando envios para o Telegram...")
    todas_as_vagas = [("Gupy", v) for v in vagas_gupy] + [("Remotar", v) for v in vagas_remotar] + [("LinkedIn", v) for v in vagas_in]
    
    if not todas_as_vagas:
        print("⚠️ Nenhuma vaga passou pela triagem.")
    else:
        print(f"🔥 {len(todas_as_vagas)} VAGAS ENCONTRADAS! Disparando para o Telegram...")
        for plataforma, vaga in todas_as_vagas:
            enviar_telegram(vaga, plataforma)
            await asyncio.sleep(1)

if __name__ == "__main__":
    asyncio.run(main())
