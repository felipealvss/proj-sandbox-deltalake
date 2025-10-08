import boto3
import os
import json
import duckdb
import pandas as pd
from typing import Set, List, Tuple

# --- Configurações Fixas do Ambiente Docker ---
FIXED_BUCKET_NAME = "projeto-unifor-myawsbucket-493834426446"
AWS_PROFILE = "docker-manual-profile" 
AWS_REGION = "sa-east-1"
# O diretório persistente no container, mapeado para sua máquina local
WORKSPACE_DIR = "/workspace"


# --- Autenticação ---
# Boto3 busca as credenciais no perfil definido no docker-compose.yml
session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
s3_client = session.client("s3")


def list_all_objects(client, bucket, prefix):
    """Função auxiliar para listar todos os objetos em um prefixo S3 (usando paginação)."""
    paginator = client.get_paginator('list_objects_v2')
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        for item in page.get('Contents', []):
            yield item

def get_delta_active_files(delta_table_prefix: str) -> Set[str]:
    """
    Lê o _delta_log no S3, rastreia 'add' e 'remove' e 
    retorna o conjunto de caminhos relativos dos arquivos de dados ativos.
    """
    log_prefix = f"{delta_table_prefix}/_delta_log/"
    active_files = set()
    
    print(f"Buscando log Delta em: s3://{FIXED_BUCKET_NAME}/{log_prefix}")
    
    # 1. Lista e ordena os arquivos de log
    log_files = [
        obj['Key'] for obj in list_all_objects(s3_client, FIXED_BUCKET_NAME, log_prefix) 
        if obj['Key'].endswith('.json') and not obj['Key'].endswith('.crc')
    ]
    
    if not log_files:
        raise RuntimeError(f"Nenhum arquivo JSON do _delta_log encontrado para o prefixo: {delta_table_prefix}")
    
    # Ordenação é crucial para processar transações na ordem correta
    log_files_sorted = sorted(log_files)
    
    # 2. Processa cada arquivo de log para encontrar 'add' e 'remove'
    for log_key in log_files_sorted:
        obj = s3_client.get_object(Bucket=FIXED_BUCKET_NAME, Key=log_key)
        body = obj['Body'].read().decode('utf-8')
        
        for line in body.strip().split('\n'):
            # --- Correção 3: Tratamento de exceção específico para JSON malformado ---
            if not line.strip():
                continue
            try:
                entry = json.loads(line)
                if 'add' in entry and 'path' in entry['add']:
                    active_files.add(entry['add']['path'])
                elif 'remove' in entry and 'path' in entry['remove']:
                    active_files.discard(entry['remove']['path'])
            except json.JSONDecodeError as e:
                # Caso a linha do log Delta não seja um JSON válido (raro, mas defensivo)
                print(f"AVISO: Linha de log inválida em {log_key}. Erro: {e}")
                continue # Pula para a próxima linha
                
    return active_files

# --- Correção 5: Alterada a assinatura de retorno para incluir o total_registros como int ---
def run_delta_download_and_query(delta_table_prefix: str) -> Tuple[bool, str, int, str]:
    """
    Executa o fluxo completo:
    1. Calcula arquivos ativos Delta.
    2. Baixa (se necessário) os arquivos ativos para o disco local persistente (/workspace).
    3. Roda uma consulta DuckDB nos arquivos locais.
    
    Returns:
        Tuple[bool, str, int, str]: (Sucesso, Mensagem, Total de Registros, Caminho Local)
    """
    
    print(f"Iniciando pipeline para prefixo: {delta_table_prefix}")
    
    # --- 1. Definindo Caminhos ---
    # Caminho local de destino dentro do volume persistente /workspace
    local_target_dir = os.path.join(WORKSPACE_DIR, delta_table_prefix)
    os.makedirs(local_target_dir, exist_ok=True)
    
    total_registros = 0 # Valor de retorno padrão em caso de falha ou vazio

    try:
        # --- 2. Calculando Arquivos Ativos ---
        active_files = get_delta_active_files(delta_table_prefix)
        print(f"Log Delta processado: {len(active_files)} arquivos ativos encontrados.")

        if not active_files:
            return True, "Nenhum arquivo ativo para download.", 0, local_target_dir

        # --- 3. Download dos Arquivos (Com Checagem Local) ---
        downloaded_count = 0
        
        for i, rel_path in enumerate(active_files):
            s3_key = f"{delta_table_prefix}/{rel_path}"
            # O caminho local deve preservar a estrutura de partição (se houver)
            local_file_path = os.path.join(local_target_dir, rel_path)
            
            # Garante que o diretório pai do arquivo existe (para caminhos particionados)
            os.makedirs(os.path.dirname(local_file_path), exist_ok=True)
            
            # --- Correção 1: Checagem de existência local para idempotência ---
            if os.path.exists(local_file_path):
                continue
                
            s3_client.download_file(FIXED_BUCKET_NAME, s3_key, local_file_path)
            downloaded_count += 1
            
            print(f"Baixando ({i+1}/{len(active_files)}): {rel_path}")
        
        print(f"Download/Atualização concluída: {downloaded_count} novos arquivos baixados em {local_target_dir}")
        
        # --- 4. Leitura com DuckDB ---
        
        # Conexão DuckDB
        db_path = os.path.join(WORKSPACE_DIR, "delta_cache.duckdb")
        con = duckdb.connect(db_path)
        
        print(f"Iniciando consulta DuckDB nos arquivos locais: {local_target_dir}")
        
        con.execute("INSTALL delta; LOAD delta;")
        
        # O DuckDB irá ler todos os arquivos .parquet dentro do diretório, incluindo partições (RECURSIVE=TRUE)
        parquet_glob = os.path.join(local_target_dir, "**/*.parquet")
        
        # Cria uma tabela no DuckDB a partir dos arquivos baixados
        query = f"CREATE OR REPLACE TABLE data_table AS SELECT * FROM read_parquet('{local_target_dir}')"
        con.execute(query)
        
        # Executa uma consulta de contagem para validação
        count_query = "SELECT COUNT(*) AS total_registros FROM data_table"
        result_df = con.execute(count_query).fetchdf()
        
        con.close()
        
        # --- Correção 5: Extrai e retorna a contagem como INT ---
        total_registros = int(result_df.iloc[0]['total_registros'])
        
        return True, f"Pipeline executado com sucesso! {downloaded_count} novos arquivos baixados.", total_registros, local_target_dir

    except RuntimeError as re:
        # Erros relacionados ao log Delta (e.g., arquivo não encontrado, erro S3)
        return False, f"Erro de Configuração ou Log Delta: {str(re)}", total_registros, local_target_dir
    except Exception as e:
        # Erros gerais (permissão, conexão S3)
        return False, f"Erro Fatal na Execução: {str(e)}", total_registros, local_target_dir
