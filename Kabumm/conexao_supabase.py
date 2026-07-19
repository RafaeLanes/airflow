import os
from dotenv import load_dotenv
from supabase import create_client, Client
import pandas as pd
load_dotenv()


class ConexaoSupabase:

    def __init__(self):
        url_public = os.getenv('NEXT_PUBLIC_SUPABASE_URL')
        key_public = os.getenv('NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY')

        self.client: Client = create_client(url_public, key_public)

    def search_dados(self,tabela):
        response = self.client.table(tabela).select("*").execute()
        return response.data
    
    def insert_dados(self, tabela, df):
        df_limpo = df.copy()
        for col in df_limpo.columns:
            df_limpo[col] = df_limpo[col].apply(lambda x: None if pd.isna(x) else x)
        dados = df_limpo.to_dict(orient="records")
        response = self.client.table(tabela).insert(dados).execute()
        return response.data
    def upsert_dados(self, tabela, dados, on_conflict):
        response = self.client.table(tabela).upsert(dados, on_conflict=on_conflict).execute()
        return response.data
