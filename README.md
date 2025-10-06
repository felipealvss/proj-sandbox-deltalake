# 🧱 Projeto Sandbox Delta Lake

## 📘 Visão Geral

Este projeto apresenta uma **proposta de implementação de um ambiente sandbox em nuvem**, voltado à **produtividade e redução de custos** em operações de dados.  
A iniciativa foi desenhada para servir como um **ambiente modular**, que une práticas modernas de engenharia de dados e workflows reprodutíveis via contêineres Docker.

A arquitetura é composta por **dois subprojetos complementares**, cada um com um propósito distinto, mas interligados sob o mesmo ecossistema Delta Lake.

---

## ⚙️ Estrutura de Diretórios

```

proj-sandbox-deltalake/
│
├── pipeline-etl/        # Container de dados (ETL + Delta Lake)
│   ├── src/             # Códigos de ingestão, transformação e dashboard
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── poetry.lock
│   └── README.md
│
├── docker-aws/          # Container sandbox de desenvolvimento em nuvem
│   ├── app.py
│   ├── data_pipeline.py
│   ├── Dockerfile
│   ├── docker-compose.yml
│   ├── pyproject.toml
│   ├── poetry.lock
│   └── README.md
│
└── README.md             # (este arquivo)

```

---

## 🚀 Componentes Principais

### 🧩 1. `pipeline-etl` — Container de Dados

Este módulo implementa o **pipeline principal de ingestão e processamento de dados**, estruturado segundo o modelo **Delta Lake** com arquitetura **medalhão (Bronze, Silver e Gold)**.

#### Funcionalidades:
- Consumo automatizado de dados via API pública;
- Armazenamento dos dados brutos (camada Bronze);
- Processamento e enriquecimento (camadas Silver e Gold);
- Envio e versionamento dos dados em **bucket S3**;
- Automação orquestrada por scripts Python e shell (`run_pipeline.sh`);
- Interface visual com painel Streamlit (`Painel_ETL.py`).

O container é orientado à **reprodutibilidade dos experimentos de dados**, permitindo a execução completa do fluxo ETL em ambiente isolado.

---

### 🧠 2. `docker-aws` — Container Sandbox de Desenvolvimento

O módulo `docker-aws` representa o **ambiente de desenvolvimento sandbox**:  
um contêiner leve e portátil, pré-configurado com **ferramentas, bibliotecas e conectores** voltados à manipulação de dados em formato **Delta Lake**.

#### Objetivo:
Fornecer uma base ágil e consistente para experimentação, prototipagem e análises de dados sem necessidade de provisionar infraestrutura em nuvem.

#### Características:
- Ambiente Python com dependências controladas via Poetry;
- Ferramentas de integração com buckets S3 e manipulação Delta;
- Execução simplificada via `docker-compose`;
- Scripts de apoio para pipelines exploratórios (`data_pipeline.py`, `app.py`).

Este container reflete uma **abordagem “sandbox-as-a-service”**, permitindo desenvolver, testar e validar soluções de dados com custo mínimo.

---

## 🔗 Integração entre os Containers

Os dois subprojetos se complementam dentro da proposta do **Sandbox Delta Lake**:

| Container | Função Principal | Papel no Ecossistema |
|------------|------------------|----------------------|
| `pipeline-etl` | Processamento e geração de dados estruturados | Fornece datasets Delta otimizados em S3 |
| `docker-aws` | Exploração e desenvolvimento sobre dados Delta | Permite consultas, transformações e análises em ambiente controlado |

Essa combinação forma uma **plataforma modular de engenharia de dados**, capaz de ser executada localmente ou expandida para um ambiente em nuvem real (AWS, MinIO, etc).

---

## 🧭 Objetivo Geral

Demonstrar como um ambiente **sandbox de dados** pode ser criado de forma:
- Econômica;
- Modular;
- Reprodutível;
- Compatível com a arquitetura Delta Lake.

A proposta oferece uma base prática para equipes de dados validarem fluxos ETL, testarem integrações e otimizarem operações sem custos de infraestrutura elevados.

---

## 👥 Equipe de Projeto

- **Benício Bezerra de Abreu Carneiro** — Matrícula: 2419566-0  
- **Felipe Alves da Silva** — Matrícula: 2329032

---

📄 *Este repositório serve como referência de arquitetura e boas práticas para a criação de ambientes sandbox de dados em nuvem, com foco em produtividade e eficiência operacional.*
```
