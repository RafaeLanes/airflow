import os
import platform
from playwright.sync_api import sync_playwright

def obter_caminho_chrome():
    """Identifica o caminho padrão do Google Chrome no seu sistema."""
    sistema = platform.system()
    if sistema == "Windows":
        # Caminhos padrão no Windows 64-bit e 32-bit
        caminhos = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
        ]
        for caminho in caminhos:
            if os.path.exists(caminho):
                return caminho
    elif sistema == "Darwin":  # macOS
        return "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    elif sistema == "Linux":
        return "/usr/bin/google-chrome"
    return None

caminho_chrome = obter_caminho_chrome()

if not caminho_chrome:
    print("❌ Google Chrome não foi encontrado nos caminhos padrão. Certifique-se de que ele está instalado.")
else:
    with sync_playwright() as p:
        # Iniciamos o SEU Google Chrome real instalado na máquina
        browser = p.chromium.launch_persistent_context(
            user_data_dir="./perfil_temporario_chrome",  # Cria uma pasta temporária para o perfil
            executable_path=caminho_chrome,
            headless=False,  # Obrigatoriamente visível para você interagir
            args=[
                "--disable-blink-features=AutomationControlled", # Esconde que é automação
                "--start-maximized"
            ]
        )
        
        page = browser.pages[0]
        
        # Acessa a página de login do Mercado Livre
        print("Abrindo o Mercado Livre no seu Chrome real...")
        page.goto("https://www.mercadolivre.com.br", wait_until="networkidle")
        
        print("\n👉 Por favor, digite seu e-mail, senha e passe pelo Captcha normalmente na janela que abriu.")
        print("👉 Assim que você estiver logado com sucesso e visualizar a página inicial do Mercado Livre, volte aqui no terminal.")
        
        input("\nPressione [ENTER] AQUI NO TERMINAL somente após concluir o login com sucesso...")
        
        # Salva o estado da sessão (cookies e tokens gerados pelo login bem-sucedido)
        browser.storage_state(path="sessao_mercadolivre.json")
        print("\n✅ Sessão de login salva com sucesso no arquivo 'sessao_mercadolivre.json'!")
        
        browser.close()