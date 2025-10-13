import streamlit as st
import os

# --- Configurações Fixas do Ambiente ---
# Caminho do volume compartilhado no contêiner Streamlit
WORKSPACE_DIR = "/app"
DELTA_PATH = os.path.join(WORKSPACE_DIR, "bronze/tb_salarios")
BRONZE_PATH = os.path.join(WORKSPACE_DIR, "bronze/tb_salarios")

# Lista de pacotes Maven COMPLETA E ESTÁVEL (sem vírgula final desnecessária)
ALL_MAVEN_PACKAGES = (
    "io.delta:delta-core_2.12:2.4.0,"
    "org.apache.hadoop:hadoop-aws:3.3.1,"
    "com.amazonaws:aws-java-sdk-bundle:1.11.901"
)

# 🛑 CORREÇÃO DE ERRO DE ESTADO: Inicializa o estado no escopo do módulo
if 'spark_session' not in st.session_state:
    st.session_state['spark_session'] = None


def create_new_spark_session():
    """Cria e retorna uma nova sessão Spark (usada apenas no primeiro clique ou após erro)."""
    # Importação LOCAL (lazy import)
    try:
        from pyspark.sql import SparkSession
    except ImportError as e:
        st.error(f"Erro de Importação: O PySpark não está acessível no PATH do Python.")
        return None

    # Encerra qualquer sessão ativa antes de criar uma nova
    try:
        if st.session_state.spark_session:
            st.session_state.spark_session.stop()
    except Exception:
        pass

    st.info("Iniciando a sessão Spark...")

    try:
        # CORREÇÃO FINAL DE CLASSPATH: Injetamos todos os pacotes críticos.
        # Observação: O Dockerfile já define PYSPARK_SUBMIT_ARGS para forçar a inclusão em tempo de inicialização.
        spark = (
            SparkSession.builder
            .appName("DeltaSparkSandbox")
            .master("local[*]")
            .config("spark.jars.packages", ALL_MAVEN_PACKAGES)
            .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
            .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
            .getOrCreate()
        )
        spark.sparkContext.setLogLevel("WARN")
        st.session_state['spark_session'] = spark  # Salva a sessão ativa
        st.success("Sessão Spark Iniciada com Sucesso!")
        return spark
    except Exception as e:
        st.error(f"❌ Falha ao iniciar a sessão Spark (JVM). Erro: '{e}'")
        st.warning("O problema de Classloader persiste. Tente fazer um 'docker-compose down -v' para limpar o cache do Maven e do Volume, e reconstrua a imagem.")
        return None


def run_pyspark_page():
    """Define a página de Processamento PySpark."""
    st.title("⚡ Processamento PySpark (Delta Lake)")
    st.markdown("Use esta página para validar o ambiente **Spark/Delta** e executar operações em larga escala.")

    # Verifica se os dados existem antes de tentar criar a sessão
    if not os.path.exists(DELTA_PATH):
        st.error(f"O caminho Delta local ({DELTA_PATH}) não foi encontrado.")
        st.warning("Por favor, execute o pipeline na página **'1. Status do Pipeline'** para baixar os dados primeiro.")
        return

    # NOVA CHECAGEM: Confere a existência do diretório _delta_log (essencial para o Spark reconhecer uma Delta table)
    delta_log_dir = os.path.join(BRONZE_PATH, "_delta_log")
    if not os.path.isdir(delta_log_dir):
        st.error(f"O diretório `_delta_log` não foi encontrado em `{BRONZE_PATH}`.")
        st.warning(
            "O Spark precisa dos arquivos de log de transação (pasta `_delta_log`) para reconhecer a tabela Delta.\n"
            "Execute a página '1. Status do Pipeline' para baixar também os arquivos de log (_delta_log) e depois tente novamente."
        )
        return

    # CORREÇÃO APLICADA: Obtém a sessão salva ou None
    spark = st.session_state.get('spark_session')

    # Condição de Renderização antes do clique
    if spark is None:
        st.info("A infraestrutura PySpark está pronta. Clique no botão abaixo para **iniciar a sessão** e ler os dados.")
    else:
        st.subheader("Monitoramento de Jobs")
        st.info(f"Sessão Spark Ativa (Master: {spark.conf.get('spark.master')})")
        st.markdown("O link **Spark UI (porta 4040)** ficará acessível enquanto o job estiver rodando.")

    st.subheader("Teste de Leitura Delta")

    if st.button("Executar Leitura Delta (PySpark)"):
        # 1. OBTER/CRIAR SESSÃO: Tenta obter a sessão salva; se for None, cria uma nova.
        if st.session_state['spark_session'] is None:
            spark = create_new_spark_session()
        else:
            spark = st.session_state['spark_session']

        if spark is None:
            st.error("Não foi possível iniciar a sessão Spark. Verifique os logs do contêiner.")
            return

        with st.spinner("Executando job Spark para leitura e contagem..."):
            try:
                # 2. Leitura dos dados.
                df = spark.read.format("delta").load(BRONZE_PATH)

                total_registros = df.count()
                sample_data = df.limit(5).toPandas()

                st.success("✅ Leitura Delta concluída com sucesso!")
                st.metric(label="Total de Registros Processados (PySpark)", value=f"{total_registros:,}".replace(",", "."))

                st.subheader("Amostra do DataFrame")
                st.dataframe(sample_data)

            except Exception as e:
                # 3. Em caso de falha (cache), encerre a sessão para forçar uma recriação limpa.
                if st.session_state['spark_session'] is not None:
                    try:
                        st.session_state['spark_session'].stop()
                    except Exception:
                        pass
                    st.session_state['spark_session'] = None

                st.error(f"Erro fatal ao executar job PySpark/Delta: {e}")
                st.warning("⚠️ **Ação Necessária:** O cache de sistema falhou. Recarregue a página (F5) e clique novamente. Isso forçará uma recriação limpa da sessão Spark.")
            finally:
                pass
