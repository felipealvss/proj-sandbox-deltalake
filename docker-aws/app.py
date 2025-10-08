import streamlit as st
import os
import pandas as pd
# Importa tudo o que é necessário para a lógica e as constantes
from data_pipeline import run_delta_download_and_query, FIXED_BUCKET_NAME, WORKSPACE_DIR, AWS_PROFILE
from data_pipeline import s3_client 
from query_module import run_query_page # Importa a nova página de consulta

# --- Configuração da Página ---
st.set_page_config(layout="wide", page_title="Delta Lake S3 Sandbox")

# --- Lógica de Navegação (Switcher de Páginas) ---
PAGES = {
    "1. Status do Pipeline": "pipeline_status",
    "2. Análise SQL Interativa": "sql_query"
}

st.sidebar.title("Navegação")
selection = st.sidebar.radio("Selecione a Ferramenta", list(PAGES.keys()))
page_id = PAGES[selection]

# --- Páginas ---
if page_id == "pipeline_status":
    
    st.title("Delta Lake S3 Downloader & Analyzer")
    st.markdown("Use esta interface para baixar e analisar tabelas Delta ativas do AWS S3. Os logs detalhados do download estão no terminal do Docker.")

    # --- Área de Exibição de Status ---
    st.sidebar.header("Status do Ambiente")
    st.sidebar.info(f"**Bucket Alvo:** `{FIXED_BUCKET_NAME}`")
    st.sidebar.success(f"**Volume Local Persistente:** `{WORKSPACE_DIR}`")

    # --- Botão de Configuração AWS (para o usuário) ---
    st.sidebar.markdown("---")
    st.sidebar.subheader("Configuração AWS (Host)")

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
            
            # success: bool, message: str, total_registros: int, local_target_dir: str
            success, message, total_registros, local_target_dir = run_delta_download_and_query(delta_table_prefix)

        # --- 3. Feedback e Resultados ---
        st.markdown("---")
        
        if success:
            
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

elif page_id == "sql_query":
    # Executa a nova página de análise SQL
    run_query_page()