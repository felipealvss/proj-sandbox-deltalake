import streamlit as st
import os
import pandas as pd
# Importa tudo o que é necessário para a lógica e as constantes
from data_pipeline import run_delta_download_and_query, FIXED_BUCKET_NAME, WORKSPACE_DIR, AWS_PROFILE
from data_pipeline import get_delta_active_files # Para a pré-checagem
from data_pipeline import s3_client 

# --- Configuração da Página ---
st.set_page_config(layout="wide", page_title="Data Pipeline Delta S3")
st.title("Delta Lake S3 Downloader & Analyzer")
st.markdown("Use esta interface para baixar e analisar tabelas Delta ativas do AWS S3. Os logs detalhados do download estão no terminal do Docker.")

# --- Área de Exibição de Status ---
st.sidebar.header("Status do Ambiente")
st.sidebar.info(f"**Bucket Alvo:** `{FIXED_BUCKET_NAME}`")
st.sidebar.success(f"**Volume Local Persistente:** `{WORKSPACE_DIR}`")

# --- Correção 6: Implementação do Botão de Configuração AWS (para o usuário) ---
st.sidebar.markdown("---")
st.sidebar.subheader("Configuração AWS (Host)")

# O Streamlit não pode executar comandos shell na máquina host.
# Apenas exibe o comando que o usuário deve rodar no terminal para configurar o perfil.
if st.sidebar.button(f"Mostrar Comando de Configuração: {AWS_PROFILE}"):
    st.sidebar.code(f"aws configure --profile {AWS_PROFILE}", language='bash')
    st.sidebar.warning("⚠️ Execute este comando no terminal da sua **máquina host** para garantir que o perfil AWS está configurado com as credenciais corretas.")


# --- Formulário de Input ---
with st.form("pipeline_form"):
    
    # O ÚNICO INPUT DO USUÁRIO
    delta_table_prefix = st.text_input(
        "Caminho (Prefix) da Tabela Delta no S3:",
        value="bronze/tb_salarios",
        help="Exemplo: 'bronze/tb_salarios'. Este caminho deve apontar para o diretório raiz da sua tabela Delta (onde a pasta _delta_log está)."
    )
    
    # Botão de Ação
    submitted = st.form_submit_button("Executar Download & Análise")

# --- Execução do Pipeline ---
if submitted:
    if not delta_table_prefix:
        st.error("O prefixo da tabela Delta não pode ser vazio.")
        st.stop()
    
    # Executa o pipeline com um spinner para feedback de longa duração
    with st.spinner(f"Executando download e análise para `{delta_table_prefix}`. Verifique o terminal do Docker para o progresso do download..."):
        
        # --- Correção 5: Capturando os 4 valores de retorno, sendo o 3º o int total_registros ---
        # success: bool, message: str, total_registros: int, local_target_dir: str
        success, message, total_registros, local_target_dir = run_delta_download_and_query(delta_table_prefix)

    # --- 3. Feedback e Resultados ---
    st.markdown("---")
    
    if success:
        
        # A mensagem (message) já inclui a contagem de novos downloads (Correção 5)
        st.success(f"✅ Pipeline Concluído! {message}")
        st.write(f"Os arquivos foram salvos localmente em: `{local_target_dir}`")
        
        # Exibe o resultado da contagem final para o usuário
        st.metric(
            label="Total de Registros Processados (Todos os Arquivos Ativos)", 
            value=f"{total_registros:,}".replace(",", ".")
        )
        
    else:
        st.error(f"❌ Falha na Execução: {message}")
        st.warning("Verifique o terminal do Docker para logs detalhados (erros de conexão, permissão ou caminho S3).")
