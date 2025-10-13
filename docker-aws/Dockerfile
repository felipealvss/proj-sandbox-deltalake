# --- ESTRATÉGIA FINAL: Imagem Spark Oficial (Ubuntu Base) ---
FROM spark:3.4.1-scala2.12-java11-python3-ubuntu

# Variáveis de ambiente
ENV WORKSPACE_DIR="/app"
ENV SPARK_VERSION="3.4.1" \
    DELTA_CORE_VERSION="2.4.0" \
    SCALA_VERSION="2.12" 

# CORREÇÃO CRÍTICA: Variável de ambiente PySpark para injeção de pacotes Maven
ENV DELTA_PACKAGES="io.delta:delta-core_${SCALA_VERSION}:${DELTA_CORE_VERSION},org.apache.hadoop:hadoop-aws:3.3.1,com.amazonaws:aws-java-sdk-bundle:1.11.901"
ENV PYSPARK_SUBMIT_ARGS="--packages ${DELTA_PACKAGES} pyspark-shell"

# O usuário padrão é 'root' na base Ubuntu.
USER root

# Instalação de ferramentas de build e libs
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    procps \
    curl \
    && rm -rf /var/lib/apt/lists/*

# --- INSTALAÇÃO EM CAMADAS (Respiro de Memória) ---

# Camada 1: Instala dependências leves e de aplicação (sem DuckDB/Pandas/Pyspark)
RUN pip install --no-cache-dir \
    streamlit \
    boto3 \
    pyspark==3.4.1 \
    pandas

# Camada 2: Instalação isolada do DuckDB (isolando o pico de C++)
RUN pip install --no-cache-dir duckdb --prefer-binary

# Camada 2: Instalação isolada do sqlmesh (isolando o pico de C++)
RUN pip install --no-cache-dir sqlmesh --prefer-binary

# Configurações de permissão e diretório de trabalho
RUN mkdir -p ${WORKSPACE_DIR} && chmod -R 777 ${WORKSPACE_DIR}

WORKDIR ${WORKSPACE_DIR} 

# COPIA SEUS CÓDIGOS
COPY . .

# Comando de entrada: Streamlit (executado diretamente)
CMD ["streamlit", "run", "app.py", "--server.port", "8501", "--server.address", "0.0.0.0"]
