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
# CORREÇÃO: O diretório persistente no container Streamlit (que mapeia para o volume nomeado)
WORKSPACE_DIR = "/app"

# --- Autenticação ---
# Boto3 busca as credenciais no perfil definido no docker-compose.yml
session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
s3_client = session.client("s3")


def list_all_objects(client, bucket, prefix):
    """Função auxiliar para listar todos os objetos em um prefixo S3 (usando paginação)."""
    paginator = client.get_paginator('list_objects_v2')
    # Use um máximo de 1000 itens para evitar time-outs
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix, PaginationConfig={'MaxItems': 1000}):
        for item in page.get('Contents', []):
            yield item


def get_delta_active_files(delta_table_prefix: str) -> Tuple[Set[str], List[str]]:
    """
    Lê o _delta_log no S3 para retornar:
      - active_files: conjunto de caminhos relativos dos arquivos ativos.
      - log_files_sorted: lista ordenada dos keys dos logs (para download local).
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
            if not line.strip():
                continue
            try:
                entry = json.loads(line)
                if 'add' in entry and 'path' in entry['add']:
                    active_files.add(entry['add']['path'])
                elif 'remove' in entry and 'path' in entry['remove']:
                    active_files.discard(entry['remove']['path'])
            except json.JSONDecodeError as e:
                print(f"AVISO: Linha de log inválida em {log_key}. Erro: {e}")
                continue

    return active_files, log_files_sorted


def run_delta_download_and_query(delta_table_prefix: str) -> Tuple[bool, str, int, str]:
    """
    Executa o fluxo completo:
    1. Calcula arquivos ativos Delta e lista de logs.
    2. Baixa (se necessário) os arquivos ativos para o disco local persistente (/app).
    3. Baixa também o diretório _delta_log (JSONs e checkpoints) para local_target_dir/_delta_log.
    4. Roda uma consulta DuckDB nos arquivos locais.
    """

    print(f"Iniciando pipeline para prefixo: {delta_table_prefix}")

    # --- 1. Definindo Caminhos ---
    # Caminho local de destino dentro do volume persistente /app
    local_target_dir = os.path.join(WORKSPACE_DIR, delta_table_prefix)
    # Garante que o diretório raiz para os dados existe
    os.makedirs(local_target_dir, exist_ok=True)

    total_registros = 0

    try:
        # --- 2. Calculando Arquivos Ativos E O LOG ---
        active_files, log_files_sorted = get_delta_active_files(delta_table_prefix)
        print(f"Log Delta processado: {len(active_files)} arquivos ativos encontrados.")

        if not active_files:
            # Ainda assim, baixamos os logs se houver (para garantir que o Spark consiga identificar a tabela)
            # (Se get_delta_active_files retornou vazio, já teria lançado RuntimeError; aqui segue a lógica normal)
            return True, "Nenhum arquivo ativo para download.", 0, local_target_dir

        # --- 3. SALVAR O _delta_log LOCALMENTE ---
        local_delta_log_dir = os.path.join(local_target_dir, "_delta_log")
        os.makedirs(local_delta_log_dir, exist_ok=True)

        downloaded_logs = 0
        for log_key in log_files_sorted:
            basename = os.path.basename(log_key)
            local_log_path = os.path.join(local_delta_log_dir, basename)
            if not os.path.exists(local_log_path):
                # Faz o download do JSON de log
                s3_client.download_file(FIXED_BUCKET_NAME, log_key, local_log_path)
                downloaded_logs += 1
                print(f"Baixando log: {log_key} -> {local_log_path}")

        # Tenta também baixar checkpoint(s) se existirem (opcional)
        # Ex.: _delta_log/_last_checkpoint, _delta_log/checkpoint-00000000000000000010
        # Lista objetos com prefix _delta_log/ para pegar arquivos não-JSON também
        # (Usuário já listou JSONs; aqui vamos listar tudo e tentar baixar arquivos que comecem por 'checkpoint' ou '_last_checkpoint')
        for obj in list_all_objects(s3_client, FIXED_BUCKET_NAME, f"{delta_table_prefix}/_delta_log/"):
            key = obj['Key']
            basename = os.path.basename(key)
            local_log_path = os.path.join(local_delta_log_dir, basename)
            if basename.startswith("checkpoint") or basename == "_last_checkpoint":
                if not os.path.exists(local_log_path):
                    try:
                        s3_client.download_file(FIXED_BUCKET_NAME, key, local_log_path)
                        print(f"Baixando checkpoint/log auxiliar: {key} -> {local_log_path}")
                    except Exception as e:
                        print(f"AVISO: não foi possível baixar {key}: {e}")

        # --- 4. Download dos Arquivos Parquet Ativos (Com Checagem Local) ---
        downloaded_count = 0
        local_parquet_files = []  # Lista de arquivos parquet baixados/existentes

        for i, rel_path in enumerate(active_files):
            s3_key = f"{delta_table_prefix}/{rel_path}"
            local_file_path = os.path.join(local_target_dir, rel_path)

            # Garante que o diretório pai do arquivo existe (para caminhos particionados)
            os.makedirs(os.path.dirname(local_file_path), exist_ok=True)

            # Checagem de existência local para idempotência
            if os.path.exists(local_file_path):
                local_parquet_files.append(local_file_path)
                continue

            s3_client.download_file(FIXED_BUCKET_NAME, s3_key, local_file_path)
            downloaded_count += 1
            local_parquet_files.append(local_file_path)  # Adiciona o novo arquivo à lista

            print(f"Baixando ({i+1}/{len(active_files)}): {rel_path}")

        print(f"Download/Atualização concluída: {downloaded_count} novos arquivos salvos em {local_target_dir}")
        if downloaded_logs:
            print(f"Logs _delta_log salvos/atualizados em: {local_delta_log_dir} ({downloaded_logs} novos arquivos)")

        # --- 5. Leitura com DuckDB ---
        # Conexão DuckDB (salva no volume compartilhado /app)
        db_path = os.path.join(WORKSPACE_DIR, "delta_cache.duckdb")
        con = duckdb.connect(db_path)

        # A lista de arquivos é convertida em string formatada para a função read_parquet
        files_for_duckdb = [f"'{f}'" for f in local_parquet_files]
        files_list_string = f"[{', '.join(files_for_duckdb)}]"

        print(f"Iniciando consulta DuckDB nos {len(local_parquet_files)} arquivos...")

        con.execute("INSTALL delta; LOAD delta;")

        # Cria uma tabela no DuckDB a partir da LISTA EXPLÍCITA de arquivos
        query = f"CREATE OR REPLACE TABLE data_table AS SELECT * FROM read_parquet({files_list_string})"
        con.execute(query)

        # Executa uma consulta de contagem para validação
        count_query = "SELECT COUNT(*) AS total_registros FROM data_table"
        result_df = con.execute(count_query).fetchdf()

        con.close()

        total_registros = int(result_df.iloc[0]['total_registros'])

        return True, f"Pipeline executado com sucesso! {downloaded_count} novos arquivos baixados.", total_registros, local_target_dir

    except RuntimeError as re:
        # Erros relacionados ao log Delta (e.g., arquivo não encontrado, erro S3)
        return False, f"Erro de Configuração ou Log Delta: {str(re)}", total_registros, local_target_dir
    except Exception as e:
        # Erros gerais (permissão, conexão S3)
        return False, f"Erro Fatal na Execução: {str(e)}", total_registros, local_target_dir
