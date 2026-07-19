import requests
from bs4 import BeautifulSoup
import pandas as pd
import time

# Headers muito mais completos para tentar passar pelo anti-bot da Amazon
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
    "Accept-Encoding": "gzip, deflate, br",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Referer": "https://www.google.com/"
}

todos_os_produtos = []

# Loop pelas 3 primeiras páginas da Amazon
for pagina in range(1, 3):
    print(f"Tentando coletar a página {pagina} da Amazon...")
    
    # URL estruturada com a paginação da Amazon
    url = f"https://www.amazon.com.br/s?k=monitor+portatil&page={pagina}&ref=sr_pg_{pagina}"
    
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        
        if resp.status_code == 503:
            print("A Amazon bloqueou a requisição (Erro 503). Tente novamente mais tarde.")
            break
            
        soup = BeautifulSoup(resp.text, "html.parser")
        
        # Encontra todos os blocos de produtos na página
        blocos_produtos = soup.find_all("div", {"data-component-type": "s-search-result"})
        
        if not blocos_produtos:
            print("Nenhum produto encontrado nesta página ou fomos barrados pelo Captcha.")
            break
            
        for bloco in blocos_produtos:
            # Extraindo o título
            tag_titulo = bloco.find("h2")
            titulo = tag_titulo.text.strip() if tag_titulo else None
            
            # Extraindo o preço (A Amazon divide o preço em duas tags: inteiros e centavos)
            tag_preco_inteiro = bloco.find("span", {"class": "a-price-whole"})
            tag_preco_centavos = bloco.find("span", {"class": "a-price-fraction"})
            
            if tag_preco_inteiro:
                preco_str = tag_preco_inteiro.text.replace(".", "").replace(",", "")
                centavos_str = tag_preco_centavos.text if tag_preco_centavos else "00"
                preco = float(f"{preco_str}.{centavos_str}")
            else:
                preco = None
                
            # Extraindo a avaliação (ex: 4.5 de 5 estrelas)
            tag_avaliacao = bloco.find("span", {"class": "a-icon-alt"})
            avaliacao = tag_avaliacao.text if tag_avaliacao else None
            
            # Monta o dicionário do produto manual
            produto = {
                "name": titulo,
                "price": preco,
                "rating": avaliacao
            }
            
            todos_os_produtos.append(produto)
            
        print(f"Página {pagina} processada com sucesso.")
        
        # Na Amazon o "time.sleep" precisa ser MAIOR para evitar bloqueios rápidos
        time.sleep(60)
        normalizado = pd.json_normalize(todos_os_produtos)
        normalizado.to_excel(f"Monitores_Amazon_{pagina}.xlsx", index=False)
        
    except Exception as e:
        print(f"Erro na página {pagina}: {e}")
        pass

# Se conseguimos pegar dados, salvamos com o json_normalize
if todos_os_produtos:
    normalizado = pd.json_normalize(todos_os_produtos)
    normalizado.to_excel("Monitores_Amazon.xlsx", index=False)
    print(f"Sucesso! {len(todos_os_produtos)} produtos salvos.")
else:
    print("Nenhum dado pôde ser extraído da Amazon desta vez.")