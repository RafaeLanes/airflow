import requests
from bs4 import BeautifulSoup
import json
import pandas as pd
import time

headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

# Lista vazia para acumular os produtos de TODAS as páginas
todos_os_produtos = []

produto = 'monitor-portatil'
# Vamos rodar um loop para pegar as 3 primeiras páginas (ajuste o número se quiser mais)
for pagina in range(1, 4):
    print(f"Coletando dados da página {pagina}...")
    
    # Adicionamos o número da página dinamicamente na URL
    url = f"https://www.kabum.com.br/busca/{produto}?page_number={pagina}"
    
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(resp.text, "html.parser")
        script_tag = soup.find("script", id="__NEXT_DATA__")
        
        data = json.loads(script_tag.string)
        page_props = data["props"]["pageProps"]
        
        # Extrai a lista de produtos da página atual
        produtos_da_pagina = page_props["data"]["catalogServer"]["data"]
        
        # Se a página vier vazia, significa que chegamos ao fim dos resultados
        if not produtos_da_pagina:
            print("Não há mais produtos. Encerrando.")
            break
            
        # .extend() adiciona os itens dessa lista dentro da lista principal
        todos_os_produtos.extend(produtos_da_pagina)
        
        # IMPORTANTE: Pausa de 2 segundos para não sobrecarregar o site e evitar bloqueios (Anti-Bot)
        time.sleep(2)
        
    except Exception as e:
        print(f"Erro ao coletar a página {pagina}: {e}")
        break

# Fora do loop, guardamos tudo no DataFrame e salvamos
if todos_os_produtos:
    normalizado = pd.json_normalize(todos_os_produtos)
    normalizado.to_excel(f"Todos_Os_{produto}.xlsx", index=False)
    print(f"Sucesso! Total de {len(todos_os_produtos)} produtos salvos no Excel.")
else:
    print("Nenhum produto foi coletado.")