# 🧪 Projeto Sandbox Delta Lake S3 & DuckDB

Este projeto estabelece um ambiente de desenvolvimento isolado (sandbox) utilizando **Docker** e **Streamlit** para interagir, baixar e analisar tabelas **Delta Lake** armazenadas no **AWS S3**.

O objetivo principal é **simular um pipeline de dados**, garantindo que apenas os arquivos **Parquet ativos** (conforme o `_delta_log`) sejam baixados para o volume persistente local e analisados rapidamente com o **DuckDB**.

---

## 🚀 Tecnologias Envolvidas

| Tecnologia | Função no Projeto |
|-------------|------------------|
| **Docker / Compose** | Criação do ambiente isolado e gerenciamento de volumes. |
| **Streamlit** | Interface web simples para interação (UI). |
| **Delta Lake Protocol** | Protocolo de dados (via `_delta_log` no S3). |
| **DuckDB** | Motor de consulta OLAP rápido, usado para analisar arquivos Parquet locais. |
| **boto3 / AWS CLI** | Autenticação e download de arquivos do AWS S3. |
| **Poetry** | Gerenciamento de dependências Python dentro do Docker. |

---

## 🛠️ Pré-requisitos

Para rodar o ambiente, você precisa ter instalado e configurado em sua máquina host:

- **Docker & Docker Compose**
- **AWS CLI** (para configurar o perfil de acesso)

---

## 🔑 Configuração de Credenciais AWS

O projeto está configurado para usar um perfil AWS nomeado:  
`docker-manual-profile`

> ⚠️ **Importante:** você deve ter este perfil configurado em sua máquina host para que o Docker possa acessá-lo.

Execute o comando abaixo (substitua pelos seus dados):

```bash
aws configure --profile docker-manual-profile
```

O arquivo `docker-compose.yml` mapeia o diretório de credenciais (`~/.aws`) para o contêiner, permitindo que o **boto3** utilize este perfil.

---

## 📂 Estrutura e Funcionamento

| Arquivo                | Descrição                                                                                                                                                                       |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **docker-compose.yml** | Define a construção da imagem, mapeia portas (8501 para Streamlit) e define o volume persistente (`.:/workspace:cached`) e as credenciais AWS.                                  |
| **Dockerfile**         | Constrói a imagem, instalando Python, Poetry, Spark, DuckDB e bibliotecas necessárias. Garante a permissão de escrita no volume `/workspace` para evitar `PermissionError`.     |
| **app.py**             | Interface Streamlit — ponto de entrada do usuário para definir o prefixo da tabela Delta e iniciar o pipeline.                                                                  |
| **data_pipeline.py**   | A lógica central. Contém funções para ler o `_delta_log` no S3, calcular os arquivos Parquet ativos, baixar esses arquivos para `/workspace` e executar consultas DuckDB neles. |

---

## ▶️ Como Executar o Projeto

Siga os passos abaixo na pasta raiz do projeto:

### 1. Reconstrua a Imagem Docker

É crucial reconstruir a imagem após as alterações no `Dockerfile` (especialmente as correções de permissão e a instalação de dependências via Poetry):

```bash
docker-compose build --no-cache
```

---

### 2. Inicie o Contêiner

Inicie o serviço principal `data_toolkit`.
O Streamlit será exposto na **porta 8501**.

```bash
docker-compose up -d
# ou, para ver os logs de execução no terminal:
docker-compose up
```

---

### 3. Acesse o Sandbox

Abra seu navegador e acesse:

🌐 [http://localhost:8501](http://localhost:8501)

---

## 💡 Uso da Aplicação Streamlit

1. **Prefix da Tabela Delta:**
   Insira o caminho base da sua tabela Delta no S3.
   Exemplo padrão:

   ```
   bronze/tb_salarios
   ```

   Esse prefixo é o diretório onde a pasta `_delta_log` reside.

2. **Execução:**
   Clique em **"Executar Download & Análise"**.

3. **Processo:**

   * O pipeline buscará o `_delta_log` no S3.
   * Verificará o estado mais recente (adições/remoções).
   * Baixará apenas os arquivos **ativos** para a pasta `/workspace/<seu-bucket>/<prefix>`.
     (A checagem local garante que ele não baixa arquivos já existentes.)
   * O **DuckDB** consultará os arquivos baixados e fará uma contagem final.

4. **Resultado:**
   A interface exibirá:

   * A contagem de registros processados;
   * O caminho local onde os arquivos foram salvos.

---

🧠 **Resumo:**
Este projeto oferece uma sandbox controlada para explorar pipelines baseados em **Delta Lake**, **S3** e **DuckDB**, possibilitando testes rápidos, consistentes e independentes de ambientes externos complexos.

---
