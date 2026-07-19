from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import pandas as pd
import time
import urllib.parse
todos_os_produtos = []

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    
    context = browser.new_context(
        viewport={'width': 1920, 'height': 1080},
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    page = context.new_page()

    for pagina in range(1, 10):
        print(f"Acessando a página {pagina} via navegador controlado...")
        url = f"https://www.amazon.com.br/s?k=monitor+portatil&page={pagina}&ref=sr_pg_{pagina}"
        
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            
            # Rolar a página ajuda a forçar o carregamento de imagens que usam lazy-loading
            page.evaluate("window.scrollTo(0, document.body.scrollHeight/2);")
            time.sleep(2)
            page.evaluate("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(1)
            
            html = page.content()
            soup = BeautifulSoup(html, "html.parser")
            
            blocos_produtos = soup.find_all("div", {"data-component-type": "s-search-result"})

            if not blocos_produtos:
                print("Nenhum produto visualizado. Pode ter aparecido um Captcha.")
                break
                
            for bloco in blocos_produtos:
                # 1. TÍTULO DO PRODUTO
                tag_titulo = bloco.find("h2")
                titulo = tag_titulo.text.strip() if tag_titulo else None
                
                #2. LINK DO PRODUTO (Decodificado e Limpo)
                link_produto = None
                if tag_titulo:
                    tag_link = tag_titulo.find_parent("a")
                    if tag_link and tag_link.has_attr("href"):
                        href = tag_link["href"]
                        
                        # Se for um link de anúncio patrocinado (/sspa/click...)
                        if "/sspa/click" in href:
                            # Extrai os parâmetros da URL
                            url_parsed = urllib.parse.urlparse(href)
                            parametros = urllib.parse.parse_qs(url_parsed.query)
                            
                            # Pega o link real que estava escondido no parâmetro 'url'
                            if 'url' in parametros:
                                link_real = parametros['url'][0]
                                link_produto = f"https://www.amazon.com.br{link_real}"
                        else:
                            # Se for um produto orgânico comum, mantém o padrão
                            link_produto = href if href.startswith("http") else f"https://www.amazon.com.br{href}"
                # 3. PREÇO (Captura o valor completo)
                tag_preco_inteiro = bloco.find("span", {"class": "a-price-whole"})
                tag_preco_centavos = bloco.find("span", {"class": "a-price-fraction"})
                
                if tag_preco_inteiro:
                    # Remove pontos/vírgulas da string do preço inteiro
                    preco_str = tag_preco_inteiro.text.replace(".", "").replace(",", "").strip()
                    centavos_str = tag_preco_centavos.text.strip() if tag_preco_centavos else "00"
                    preco = float(f"{preco_str}.{centavos_str}")
                else:
                    preco = None
                
                # 4. LINK DA IMAGEM
                tag_imagem = bloco.find("img", {"class": "s-image"})
                link_imagem = tag_imagem["src"] if tag_imagem else None
                
                # 5. NOTA MÉDIA (ESTRELAS)
                tag_estrelas = bloco.find("span", {"class": "a-icon-alt"})
                # Limpa o texto "4,5 de 5 estrelas" para pegar apenas o número "4,5"
                estrelas = tag_estrelas.text.split("de")[0].strip() if tag_estrelas else None
                
                # 6. QUANTIDADE DE AVALIAÇÕES (REVIEWS)
                # No seu HTML, ele aparece como (572) dentro de um span com a classe 's-underline-text'
                tag_reviews = bloco.find("span", {"class": "s-underline-text"})
                reviews = tag_reviews.text.replace("(", "").replace(")", "").strip() if tag_reviews else None

                # Monta o dicionário com os novos campos solicitados
                produto = {
                    "Página": pagina,
                    "Nome": titulo, 
                    "Preço (R$)": preco,
                    "Nota Média": estrelas,
                    "Total Avaliações": reviews,
                    "Link do Produto": link_produto,
                    "Link da Imagem": link_imagem
                }
                todos_os_produtos.append(produto)
                
            print(f"Página {pagina} extraída com sucesso.")
            time.sleep(3)
            
        except Exception as e:
            print(f"Erro na página {pagina}: {e}")
            break
            
    browser.close()

if todos_os_produtos:
    df = pd.json_normalize(todos_os_produtos)
    df.to_excel("Monitores_Amazon_Playwright_Completo.xlsx", index=False)
    print(f"\nFinalizado! {len(todos_os_produtos)} produtos salvos no Excel.")