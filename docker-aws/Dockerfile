# Use uma imagem base Python 3.10
FROM python:3.10-slim-bullseye

# Variáveis de ambiente
ENV SPARK_VERSION="3.4.0" \
    HADOOP_VERSION="3" \
    SPARK_HOME="/opt/spark" \
    # Define o diretório de volume conforme usado em data_pipeline.py
    WORKSPACE_DIR="/workspace" 

# Adicione o Spark e o Poetry ao PATH para que os comandos sejam reconhecidos
ENV PATH="/root/.local/bin:$SPARK_HOME/bin:$SPARK_HOME/sbin:$PATH"

# Instala ferramentas necessárias e baixa o Spark
RUN apt-get update && apt-get install -y --no-install-recommends \
    openjdk-11-jre-headless \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/* \
    && curl -o /tmp/spark.tgz "https://archive.apache.org/dist/spark/spark-$SPARK_VERSION/spark-$SPARK_VERSION-bin-hadoop$HADOOP_VERSION.tgz" \
    && tar -xzf /tmp/spark.tgz -C /opt \
    && mv /opt/spark-$SPARK_VERSION-bin-hadoop$HADOOP_VERSION $SPARK_HOME \
    && rm /tmp/spark.tgz

# Cria o diretório de volume e ajusta as permissões (REFORÇANDO A CORREÇÃO)
# Isso permite que o contêiner (rodando como root, por exemplo) escreva no volume montado pelo host.
RUN mkdir -p ${WORKSPACE_DIR} && chmod -R 777 ${WORKSPACE_DIR}

# Define o diretório de trabalho para onde o volume está montado.
# ISSO É CRUCIAL: Agora o 'app.py' no CMD será procurado em /workspace
WORKDIR ${WORKSPACE_DIR} 

# Copia os arquivos de configuração do Poetry
COPY pyproject.toml poetry.lock ./

# Instala as dependências do Poetry
RUN curl -sSL https://install.python-poetry.org | python3 - && \
    poetry config virtualenvs.create false && \
    poetry install --no-root --no-interaction --no-ansi

# Seus arquivos de código (app.py, data_pipeline.py) são fornecidos pelo volume do docker-compose.yml.
COPY . .

# Expõe a porta do Streamlit
EXPOSE 8501

# Comando padrão para iniciar a aplicação Streamlit
CMD ["poetry", "run", "streamlit", "run", "app.py", "--server.port", "8501", "--server.address", "0.0.0.0"]
