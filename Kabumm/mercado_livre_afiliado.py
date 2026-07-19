
# ==========================================
# BIBLIOTECAS PARA RODAR RASPAGEM
# ==========================================
from playwright.sync_api    import sync_playwright
from bs4                    import BeautifulSoup

# ==========================================
# OUTROS
# ==========================================
from conexao_supabase import ConexaoSupabase
import pandas as pd
import time
import os

# ==========================================
# BIBLIOTECAS PARA RODAR E-MAIL
# ==========================================
from email.mime.multipart   import MIMEMultipart
from email.mime.text        import MIMEText
import smtplib


# ==========================================
# CONFIGURAÇÕES DO ALERTA DE E-MAIL
# ==========================================
SMTP_SERVER             = "smtp.gmail.com"  # Se usar Gmail
SMTP_PORT               = 587
EMAIL_REMETENTE         = "estudoslanes@gmail.com"
EMAIL_DESTINATARIO      = ["Barretotlds@gmail.com", "rafaelsclanes@gmail.com"]
EMAIL_SENHA             = "gshy hyrt phoc evkl"
ID_AFILIADO             = "rafaelanes" 

todos_os_produtos = []
termo_busca = "Tênis da Nike feminino"
max_paginas = 5 
limite_produtos = 50
# ID de Afiliado Mercado Livre (se for usar a URL direta adaptada)


# ==========================================
# PROCESSO DE EXTRAÇÃO COM PLAYWRIGHT (Rolar & Carregar Mais)
# ==========================================
with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=True,
        args=[
            "--disable-blink-features=AutomationControlled",
            "--disable-infobars",
            "--window-size=1920,1080",
            "--start-maximized",
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-dev-shm-usage"
        ]
    )
    context = browser.new_context(
        viewport={'width': 1920, 'height': 1080},
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        extra_http_headers={"accept-language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7"}
    )
    page = context.new_page()

    url = f"https://lista.mercadolivre.com.br/{termo_busca.replace(' ', '-')}"
    print(f"Acessando a página inicial de buscas...")
    page.goto(url, wait_until="load", timeout=60000)
    
    try:
        page.wait_for_selector(".ui-search-layout", timeout=10000)
    except Exception:
        print("Aviso: Lista de produtos não apareceu. Pode ser um Captcha.")
    
    # --- LOOP PARA ROLAR E CLICAR EM "VER MAIS" ---
    produtos_carregados = 0
    tentativas_rolagem = 0
    max_tentativas = 15 # Evita loops infinitos

    while produtos_carregados < limite_produtos and tentativas_rolagem < max_tentativas:
        print(f"Rolando para carregar mais produtos (Tentativa {tentativas_rolagem + 1})...")
        
        # Rola até o final da página para forçar o carregamento de novos itens ou aparecer o botão
        page.evaluate("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)
        
        # Verifica se o botão "Ver mais" ou "Mostrar mais" está visível na tela e clica nele
        # O Mercado Livre costuma usar seletores como '.andes-button' ou contendo o texto 'Mais resultados'
        botao_mais = page.locator("button:has-text('Mais resultados')").or_(page.locator("span:has-text('Ver mais')"))
        
        if botao_mais.is_visible():
            print("Botão 'Carregar Mais' encontrado! Clicando...")
            try:
                botao_mais.click()
                time.sleep(2)
            except Exception as e:
                print(f"Não foi possível clicar no botão: {e}")
        
        # Conta quantos produtos estão renderizados no HTML atualmente
        html_atual = page.content()
        soup_atual = BeautifulSoup(html_atual, "html.parser")
        blocos_produtos = soup_atual.select("li.ui-search-layout__item")
        produtos_carregados = len(blocos_produtos)
        print(f"Total de produtos renderizados no momento: {produtos_carregados}")
        
        tentativas_rolagem += 1

    # --- EXTRAÇÃO DOS DADOS APÓS CARREGAR TUDO ---
    html = page.content()
    soup = BeautifulSoup(html, "html.parser")
    blocos_produtos = soup.select("li.ui-search-layout__item")
    
    for bloco in blocos_produtos:
        # 1. TÍTULO DO PRODUTO
        tag_titulo = bloco.find("h3", {"class": "poly-component__title-wrapper"}) or bloco.find("a", {"class": "poly-component__title"}) or bloco.find("h2")
        titulo = tag_titulo.text.strip() if tag_titulo else None
        
      # 2. LINK DO PRODUTO
        tag_link = bloco.find("a", {"class": "poly-component__title"}) or bloco.find("a")
        link_original = tag_link["href"] if tag_link and tag_link.has_attr("href") else None
        
        # --- CONVERSÃO PARA LINK DE AFILIADO (USANDO SEU MODELO) ---
        link_produto = link_original
        if link_original:
            try:
                # Remove parâmetros de rastreamento antigos do produto
                link_limpo = link_original.split("#")[0].split("?")[0]
                
                # Monta a URL de afiliado usando sua assinatura 'rafaelanes' e ferramenta '71193690'
                link_produto = (
                    f"https://www.mercadolivre.com.br/social/rafaelanes"
                    f"?matt_word=rafaelanes"
                    f"&matt_tool=71193690"
                    f"&forceInApp=true"
                    f"&url={link_limpo}"  # O link original limpo vai como parâmetro de destino
                )
            except Exception:
                link_produto = link_original
        
        # 3. PREÇO
        tag_preco_container = bloco.find("div", {"class": "poly-price__current"})
        preco = None
        if tag_preco_container:
            tag_fracao = tag_preco_container.find("span", {"class": "andes-money-amount__fraction"})
            tag_centavos = tag_preco_container.find("span", {"class": "andes-money-amount__cents"})
            
            if tag_fracao:
                inteiro_str = tag_fracao.text.replace(".", "").strip()
                centavos_str = tag_centavos.text.strip() if tag_centavos else "00"
                try:
                    preco = float(f"{inteiro_str}.{centavos_str}")
                except ValueError:
                    preco = None
        
        # 4. LINK DA IMAGEM
        tag_imagem = bloco.find("img")
        link_imagem = None
        if tag_imagem:
            link_imagem = tag_imagem.get("data-src") or tag_imagem.get("src")
        
        # 5. NOTA MÉDIA
        tag_estrelas = bloco.find("span", {"class": "polylabel-label"}) or bloco.find("span", {"class": "ui-search-reviews__rating"})
        estrelas = tag_estrelas.text.strip() if tag_estrelas else None
        
        # 6. QUANTIDADE DE AVALIAÇÕES
        tag_reviews = bloco.find("span", {"class": "poly-reviews__total"}) or bloco.find("span", {"class": "ui-search-reviews__amount"})
        reviews = tag_reviews.text.replace("(", "").replace(")", "").strip() if tag_reviews else None

        produto = {
            "Nome": titulo, 
            "Preço (R$)": preco,
            "Nota Média": estrelas,
            "Total Avaliações": reviews,
            "Link do Produto": link_produto,
            "Link da Imagem": link_imagem
        }
        
        if titulo:
            todos_os_produtos.append(produto)
            
    browser.close()

# ==========================================
# TRATAMENTO DE DADOS E ENVIO DO EMAIL
# ==========================================
if todos_os_produtos:
    os.makedirs("Kabumm", exist_ok=True)
    df = pd.DataFrame(todos_os_produtos)
    # Remove duplicados gerados na rolagem
    df = df.drop_duplicates(subset=["Nome"])
    df.to_excel(f"Kabumm/{termo_busca.replace(' ', '_')}_MercadoLivre_Playwright.xlsx", index=False)
    print(f"\nFinalizado! {len(df)} produtos salvos no Excel.")

    # --- FILTRAGEM DO TOP 10 ---
    df_filtrado = df[df["Preço (R$)"] > 150]
    df_ordenado = df_filtrado.sort_values(by="Preço (R$)", ascending=True)
    top_10 = df_ordenado.head(10)
    
    print("\nProdutos selecionados para o e-mail (Top 10 melhores preços):")
    print(top_10[["Nome", "Preço (R$)"]])

    # --- MONTAGEM DO HTML DO EMAIL ---
    linhas_tabela_html = ""
    for _, linha in top_10.iterrows():
        linhas_tabela_html += f"""
        <tr>
            <td style="padding: 10px; border-bottom: 1px solid #ddd; font-size: 14px;">{linha['Nome']}</td>
            <td style="padding: 10px; border-bottom: 1px solid #ddd; font-weight: bold; color: #00A650; white-space: nowrap;">R$ {linha['Preço (R$)']:.2f}</td>
            <td style="padding: 10px; border-bottom: 1px solid #ddd; text-align: center; width: 120px;">
                <a href="{linha['Link do Produto']}" target="_blank" style="background-color: #3483fa; color: white; padding: 8px 16px; text-decoration: none; border-radius: 4px; font-size: 12px; font-weight: bold; display: inline-block; white-space: nowrap;">Ver Produto</a>
            </td>
        </tr>
        """

    corpo_email_html = f"""
    <html>
    <body style="font-family: Arial, sans-serif; color: #333; margin: 0; padding: 20px;">
        <h2 style="color: #111;">🎯 Alerta de Preços: Top 10 Menores Valores para "{termo_busca.title()}"</h2>
        <p>Abaixo estão as 10 melhores ofertas encontradas (Links já convertidos para Afiliado se configurado):</p>
        
        <table style="width: 100%; max-width: 700px; border-collapse: collapse; margin-top: 15px;">
            <thead>
                <tr style="background-color: #f6f6f6; text-align: left;">
                    <th style="padding: 12px; border-bottom: 2px solid #3483fa;">Produto</th>
                    <th style="padding: 12px; border-bottom: 2px solid #3483fa;">Preço</th>
                    <th style="padding: 12px; border-bottom: 2px solid #3483fa; text-align: center;">Ação</th>
                </tr>
            </thead>
            <tbody>
                {linhas_tabela_html}
            </tbody>
        </table>
    </body>
    </html>
    """

    # --- DISPARO DO EMAIL ---
    msg = MIMEMultipart()
    msg['From'] = EMAIL_REMETENTE
    msg['To'] = ", ".join(EMAIL_DESTINATARIO)
    msg['Subject'] = f"🔥 Top 10 Ofertas: {termo_busca.title()}"
    msg.attach(MIMEText(corpo_email_html, 'html'))

    try:
        print("\nConectando ao servidor SMTP para envio do e-mail...")
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(EMAIL_REMETENTE, EMAIL_SENHA)
        server.sendmail(EMAIL_REMETENTE, EMAIL_DESTINATARIO, msg.as_string())
        server.quit()
        print("🚀 Alerta enviado com sucesso para todos os destinatários!")
    except Exception as e:
        print(f"❌ Falha crítica ao enviar o e-mail: {e}")
else:
    print("\nNenhum produto foi coletado.")