import streamlit as st
import os

def run_tools_page():
    """Define a página central de links para as ferramentas do container."""
    
    st.title("🧭 Container Navigator (Ferramentas Locais)")
    st.markdown("Use esta página como seu **Anaconda Navigator** para acessar as ferramentas que rodam em paralelo no container Docker.")

    st.header("Ferramentas Interativas")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Jupyter Notebook (Lab)")
        st.info("Ambiente de Notebooks interativos em Python/PySpark.")
        
        # O link aponta para a porta 8888 mapeada no docker-compose.yml
        if st.button("Abrir Jupyter Lab", help="Abre o Jupyter Lab em uma nova aba"):
            # O Streamlit não abre a aba diretamente por segurança, mas exibe o link
            st.markdown(f"[**Acessar Jupyter Lab**](http://localhost:8888)", unsafe_allow_html=True)
            
    with col2:
        st.subheader("Spark UI")
        st.info("Interface para monitorar os jobs do Apache Spark.")
        
        # O link aponta para a porta 4040 mapeada no docker-compose.yml
        if st.button("Abrir Spark UI", help="Abre a interface de monitoramento do Spark"):
            st.markdown(f"[**Acessar Spark UI**](http://localhost:4040)", unsafe_allow_html=True)

    st.markdown("---")
    
    st.header("Recursos de Engenharia de Dados")
    
    st.markdown("""
    - **DuckDB:** Usado na página **'2. Análise SQL Interativa'** para consultas rápidas no cache local.
    - **SQLMesh:** Framework de ETL (instalado, pronto para uso em futuras páginas de transformação).
    - **Delta Lake:** Protocolo de armazenamento dos dados no S3, lido diretamente pelo pipeline.
    """)