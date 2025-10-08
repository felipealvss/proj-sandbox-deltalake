import streamlit as st
import duckdb
import os
import pandas as pd

# O diretório persistente no container
WORKSPACE_DIR = "/workspace"
DB_PATH = os.path.join(WORKSPACE_DIR, "delta_cache.duckdb")

def run_query_page():
    """Define a página de Análise SQL Interativa."""
    
    st.title("🔎 Análise SQL Interativa (DuckDB)")
    st.markdown("Execute consultas SQL diretamente sobre a tabela **`data_table`** (que contém os dados Delta Lake baixados localmente).")

    # Verifica se a tabela já foi processada
    if not os.path.exists(DB_PATH):
        st.error("O banco de dados DuckDB (delta_cache.duckdb) ainda não foi criado.")
        st.warning("Por favor, navegue para a página **'1. Status do Pipeline'** e execute o download/análise de uma tabela Delta primeiro.")
        return

    st.info(f"Conexão ativa: Usando cache DuckDB em `{DB_PATH}`")

    # Campo de entrada para a query
    query = st.text_area(
        "Insira sua consulta SQL (Ex: SELECT COUNT(*), MIN(salario) FROM data_table):",
        height=150,
        value="SELECT * FROM data_table LIMIT 10"
    )

    if st.button("Executar Consulta"):
        if not query.strip():
            st.warning("Por favor, insira uma consulta SQL válida.")
            return

        # Garante que a conexão DuckDB é fechada após o uso
        con = None
        try:
            # Conecta ao banco de dados persistente
            con = duckdb.connect(DB_PATH)
            
            # Executa a query
            result_df = con.execute(query).fetchdf()

            st.success("Consulta executada com sucesso!")
            
            # Exibe o DataFrame resultante
            st.dataframe(result_df)
            
            st.caption(f"Registros retornados: {len(result_df):,}".replace(",", "."))

        except duckdb.Error as e:
            st.error(f"Erro ao executar a consulta DuckDB: {e}")
            
        except Exception as e:
            st.error(f"Erro inesperado: {e}")
            
        finally:
            if con:
                con.close()
                
# Chamada da função da página (necessário se usar app.py como switcher)
if __name__ == "__main__":
    run_query_page()