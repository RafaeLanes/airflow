import os
import json
import requests
from dotenv import load_load_env

# Carrega as variáveis do arquivo .env
load_env()

EMAIL = os.getenv("PAGSEGURO_EMAIL")
TOKEN = os.getenv("PAGSEGURO_TOKEN")
BASE_URL = "https://sandbox.api.pagseguro.com/" # URL de Sandbox (API V3)

def consultar_transacao_sandbox(transaction_id: str):
    print(f"\n🔍 Iniciando consulta para a transação: {transaction_id}...")
    
    url = f"{BASE_URL}/charges/{transaction_id}"
    
    headers = {
        "Authorization": f"Bearer {TOKEN}", # Padrão API V3
        "Accept": "application/json",
        "Content-Type": "application/json"
    }
    
    try:
        response = requests.get(url, headers=headers)
        
        # Levanta um erro caso o status code seja 4xx ou 5xx
        response.raise_for_status()
        
        dados = response.json()
        
        print("✅ Dados retornados com sucesso!")
        print("============================ PAYLOAD COMPLETO ============================")
        print(json.dumps(dados, indent=4, ensure_ascii=False))
        print("===========================================================================")
        
        return dados

    except requests.exceptions.HTTPError as http_err:
        print(f"❌ Erro HTTP retornado pela API: {http_err}")
        try:
            # Tenta exibir o erro detalhado enviado pelo PagSeguro
            print("Detalhes do erro:", json.dumps(response.json(), indent=2))
        except ValueError:
            print("Resposta bruta do erro:", response.text)
            
    except Exception as err:
        print(f"❌ Ocorreu um erro inesperado: {err}")

# === EXECUTAR O TESTE ===
if __name__ == "__main__":
    # Substitua pelo ID de uma cobrança gerada no seu Sandbox
    ID_DE_TESTE = "CHAR_1234567890abcdef" 
    consultar_transacao_sandbox(ID_DE_TESTE)