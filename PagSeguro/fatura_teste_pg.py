import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("PAGSEGURO_TOKEN")
# Note que mudamos o endpoint final para /orders conforme seu cURL
URL = "https://sandbox.api.pagseguro.com/orders" 

def criar_pedido_teste():
    print("🚀 Enviando pedido de teste (Orders API) para o Sandbox...")
    
    headers = {
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }
    
    payload = {
        "reference_id": "referencia do pedido",
        "customer": {
            "name": "Jose da Silva",
            "email": "email@test.com",
            "tax_id": "12345678909",
            "phones": [
                {
                    "country": "55",
                    "area": "11",
                    "number": "999999999",
                    "type": "MOBILE"
                }
            ]
        },
        "items": [
            {
                "reference_id": "referencia do item",
                "name": "nome do item",
                "quantity": 1,
                "unit_amount": 10000 # R$ 100,00
            }
        ],
        "shipping": {
            "address": {
                "street": "Avenida Brigadeiro Faria Lima",
                "number": "1384",
                "complement": "apto 12",
                "locality": "Pinheiros",
                "city": "São Paulo",
                "region_code": "SP", # O campo que a API de orders aceita perfeitamente
                "country": "BRA",
                "postal_code": "01452002"
            }
        },
        # Altere aqui para a URL do seu webhook do Supabase quando for testar o fluxo de ponta a ponta
        "notification_urls": [
            "https://kxoipocjkeivzowglkpx.supabase.co/functions/v1/bright-worker" 
        ],
        "charges": [
            {
                "reference_id": "referencia do pagamento",
                "description": "descricao do pagamento",
                "amount": {
                    "value": 10000,
                    "currency": "BRL"
                },
                "payment_method": {
                    "type": "CREDIT_CARD",
                    "installments": 1,
                    "capture": True, # Python usa True com maiúscula
                    "card": {
                        "number": "4111111111111111", # Cartão de teste padrão Visa
                        "exp_month": "12",
                        "exp_year": "2030", # Joguei para frente para evitar erro de cartão expirado
                        "security_code": "123",
                        "holder": {
                            "name": "Jose da Silva",
                            "tax_id": "65544332211"
                        },
                        "store": False # Python usa False com maiúscula
                    }
                }
                # Se for testar split em contas homologadas no seu sandbox, descomente abaixo:
                # , "splits": { ... } 
            }
        ]
    }
    
    try:
        response = requests.post(URL, headers=headers, json=payload)
        response.raise_for_status()
        
        dados = response.json()
        print("✅ Pedido criado com sucesso!")
        print("===========================================================================")
        print(f"ID do Pedido (Order ID): {dados.get('id')}")
        print(f"Status do Pedido: {dados.get('status')}")
        
        # Como o método é cartão com captura automática, ele já deve retornar PAID ou DECLINED
        if "charges" in dados and len(dados["charges"]) > 0:
            charge = dados["charges"][0]
            print(f"ID da Cobrança: {charge.get('id')}")
            print(f"Status do Pagamento: {charge.get('status')}")
            if "payment_response" in charge:
                print(f"Retorno do Adquirente: {charge['payment_response'].get('message')}")
        print("===========================================================================")
        
        return dados

    except requests.exceptions.HTTPError as http_err:
        print(f"❌ Erro HTTP: {http_err}")
        try:
            print("Detalhes do erro do PagSeguro:", json.dumps(response.json(), indent=2))
        except ValueError:
            print("Resposta bruta:", response.text)

if __name__ == "__main__":
    criar_pedido_teste()