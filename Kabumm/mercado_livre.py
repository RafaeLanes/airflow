
# ==========================================
# CONFIGURAÇÃO DE PATH (precisa vir ANTES do import local)
# ==========================================
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ==========================================
# BIBLIOTECAS PARA RODAR RASPAGEM
# ==========================================
from playwright.sync_api    import sync_playwright
from bs4                    import BeautifulSoup

# ==========================================
# OUTROS
# ==========================================
from conexao_supabase       import ConexaoSupabase
import pandas as pd
import time
import sys
import os

# ---------
# Conexão 
# ----------
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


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
EMAIL_DESTINATARIO      = ["rafaelsclanes@gmail.com"]
EMAIL_SENHA             = "gshy hyrt phoc evkl"

con_supa                =  ConexaoSupabase()

todos_os_produtos       = []
termos_busca             = ["Tenis Nike Femnino","Tenis da Nike Masculino"]
max_paginas             = 5 
limite_produtos         = 100


# ==========================================
# PROCESSO DE EXTRAÇÃO COM PLAYWRIGHT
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

    # LOOP EXTERNO: Percorre cada termo da lista de busca
    for termo in termos_busca:
        print(f"\n=== Iniciando busca para: {termo} ===")
        termo_formatado = termo.replace(' ', '-')
        
        for pagina in range(1, max_paginas + 1):
            print(f"Acessando a página {pagina} do Mercado Livre para '{termo}'...")
            
            if pagina == 1:
                url = f"https://lista.mercadolivre.com.br/{termo_formatado}"
            else:
                desde = ((pagina - 1) * 48) + 1
                url = f"https://lista.mercadolivre.com.br/{termo_formatado}_Desde_{desde}_NoIndex_True"
            
            try:
                page.goto(url, wait_until="load", timeout=60000)
                
                try:
                    page.wait_for_selector(".ui-search-layout", timeout=10000)
                except Exception:
                    print(f"Aviso: Lista de produtos não apareceu na página {pagina}. Pode ser um Captcha.")
                    time.sleep(5) 
                
                # Rolagem para carregar imagens (Lazy loading)
                page.evaluate("window.scrollTo(0, document.body.scrollHeight/3);")
                time.sleep(1)
                page.evaluate("window.scrollTo(0, document.body.scrollHeight/1.5);")
                time.sleep(1)
                page.evaluate("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(1)
                
                html = page.content()
                soup = BeautifulSoup(html, "html.parser")
                
                blocos_produtos = soup.select("li.ui-search-layout__item")

                if not blocos_produtos:
                    print(f"Nenhum produto visualizado nesta página para '{termo}'. Próximo termo...")
                    break
                    
                for bloco in blocos_produtos:
                    # 1. TÍTULO DO PRODUTO
                    tag_titulo = bloco.find("h3", {"class": "poly-component__title-wrapper"}) or bloco.find("a", {"class": "poly-component__title"}) or bloco.find("h2")
                    titulo = tag_titulo.text.strip() if tag_titulo else None
                    
                    # 2. LINK DO PRODUTO
                    tag_link = bloco.find("a", {"class": "poly-component__title"}) or bloco.find("a")
                    link_produto = tag_link["href"] if tag_link and tag_link.has_attr("href") else None
                    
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
                        "termo_pesquisa": termo,  # Identifica de qual busca veio o produto
                        "Página": pagina,
                        "Nome": titulo, 
                        "Preço (R$)": preco,
                        "Nota Média": estrelas,
                        "Total Avaliações": reviews,
                        "Link do Produto": link_produto,
                        "Link da Imagem": link_imagem
                    }
                    
                    if titulo:
                        todos_os_produtos.append(produto)
                    
                print(f"Página {pagina} de '{termo}' extraída com sucesso. ({len(blocos_produtos)} itens)")
                time.sleep(5)
                
            except Exception as e:
                print(f"Erro na página {pagina} para '{termo}': {e}")
                break
                
    browser.close()

def resumo_qualidade(df):
    resumo = pd.DataFrame({
        "tipo": df.dtypes,
        "total_linhas": len(df),
        "preenchidos": df.count(),
        "nulos": df.isnull().sum(),
        "% nulos": (df.isnull().sum() / len(df) * 100).round(2),
        "valores_unicos": df.nunique()
    })
    return resumo


# ==========================================
# TRATAMENTO DE DADOS E ENVIO DO EMAIL
# ==========================================
if todos_os_produtos:
    os.makedirs("Kabumm", exist_ok=True)
    df = pd.DataFrame(todos_os_produtos)
    df["plataforma"] = 'Mercado Livre'
    
    print("\nResumo da qualidade dos dados extraídos:")
    print(resumo_qualidade(df))
    
    # Renomeando as colunas
    df = df.rename(columns={
        "Página": "pagina",
        "Nome": "nome",
        "Preço (R$)": "preco",
        "Nota Média": "nota_media",
        "Total Avaliações": "total_avaliacoes",
        "Link do Produto": "link_produto",
        "Link da Imagem": "link_imagem"
    })

    # Remove colunas desnecessárias antes de subir para o banco
    df_db = df.drop(columns=['total_avaliacoes', 'nota_media'])
    
    # Insere dados no Supabase
    con_supa.insert_dados("produtos_mercado_livre", df_db)
    
    # --- MONTAGEM DO HTML DO EMAIL COM ABAS OU SEÇÕES PARA CADA TERMO ---
    tabelas_html_consolidadas = ""
    
    for termo in termos_busca:
        # Filtra os produtos correspondentes a este termo específico
        df_termo = df[df['termo_pesquisa'] == termo]
        
        # Remove duplicados e ordena por preço
        df_ordenado = df_termo.drop_duplicates(subset=["nome"]).sort_values(by="preco", ascending=True)
        
        # Pega as top 10 ofertas
        top_10 = df_ordenado.head(10)
        
        if top_10.empty:
            continue
            
        linhas_tabela_html = ""
        for _, linha in top_10.iterrows():
            # Tratamento para evitar quebra caso o preço seja nulo
            preco_formatado = f"R$ {linha['preco']:.2f}" if pd.notnull(linha['preco']) else "N/A"
            
            linhas_tabela_html += f"""
            <tr>
                <td style="padding: 10px; border-bottom: 1px solid #ddd; font-size: 14px;">{linha['nome']}</td>
                <td style="padding: 10px; border-bottom: 1px solid #ddd; font-weight: bold; color: #00A650; white-space: nowrap;">{preco_formatado}</td>
                <td style="padding: 10px; border-bottom: 1px solid #ddd; text-align: center; width: 120px;">
                    <a href="{linha['link_produto']}" target="_blank" style="background-color: #3483fa; color: white; padding: 8px 16px; text-decoration: none; border-radius: 4px; font-size: 12px; font-weight: bold; display: inline-block; white-space: nowrap;">Ver Produto</a>
                </td>
            </tr>
            """
            
        # Estrutura a seção deste termo específico
        tabelas_html_consolidadas += f"""
        <h3 style="color: #3483fa; margin-top: 30px; border-bottom: 2px solid #3483fa; padding-bottom: 5px;">🔎 Resultados para: "{termo.title()}"</h3>
        <table style="width: 100%; max-width: 700px; border-collapse: collapse; margin-top: 10px; margin-bottom: 20px;">
            <thead>
                <tr style="background-color: #f6f6f6; text-align: left;">
                    <th style="padding: 12px; border-bottom: 1.5px solid #3483fa;">Produto</th>
                    <th style="padding: 12px; border-bottom: 1.5px solid #3483fa;">Preço</th>
                    <th style="padding: 12px; border-bottom: 1.5px solid #3483fa; text-align: center;">Ação</th>
                </tr>
            </thead>
            <tbody>
                {linhas_tabela_html}
            </tbody>
        </table>
        """

    corpo_email_html = f"""
    <html>
    <body style="font-family: Arial, sans-serif; color: #333; margin: 0; padding: 20px;">
        <h2 style="color: #111;">🎯 Alerta de Preços: Relatório de Ofertas Mercado Livre</h2>
        <p>Abaixo estão os menores valores encontrados para os termos monitorados:</p>
        
        {tabelas_html_consolidadas}
        
        <br>
        <small style="color: #777;">Planilha completa contendo todos os dados salva localmente em: Kabumm/</small>
    </body>
    </html>
    """

    # --- DISPARO DO EMAIL ---
    msg = MIMEMultipart()
    msg['From'] = EMAIL_REMETENTE
    msg['To'] = ", ".join(EMAIL_DESTINATARIO)
    
    # Assunto adaptado para refletir múltiplos termos
    msg['Subject'] = f"[Mercado Livre] 🔥 Monitoramento de Preços: {', '.join([t.title() for t in termos_busca[:2]])}..."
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
    print("\nNenhum produto foi coletado. O e-mail não foi gerado.")