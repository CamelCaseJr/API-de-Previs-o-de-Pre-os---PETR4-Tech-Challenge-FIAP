# 🛢️ API de Previsão de Preços - PETR4

[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green.svg)](https://fastapi.tiangolo.com)
[![TensorFlow](https://img.shields.io/badge/TensorFlow-2.x-orange.svg)](https://tensorflow.org)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://docker.com)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> **Tech Challenge FIAP - Fase 4**  
> Sistema de previsão de preços de ações utilizando Machine Learning (LSTM) com API RESTful e dashboard interativo.

![Dashboard Preview](docs/images/dashboard-preview.png)

---

## 📋 Índice

- [Sobre o Projeto](#-sobre-o-projeto)
- [Arquitetura](#-arquitetura)
- [Tecnologias](#-tecnologias)
- [Funcionalidades](#-funcionalidades)
- [Instalação](#-instalação)
- [Uso](#-uso)
- [API Endpoints](#-api-endpoints)
- [Modelo de Machine Learning](#-modelo-de-machine-learning)
- [Monitoramento](#-monitoramento)
- [Estrutura do Projeto](#-estrutura-do-projeto)
- [Contribuição](#-contribuição)
- [Licença](#-licença)

---

## 🎯 Sobre o Projeto

Este projeto implementa uma **API RESTful** para previsão de preços de ações da Petrobras (PETR4) utilizando um modelo de **Deep Learning LSTM Bidirecional**. O sistema é capaz de:

- 📈 Prever preços futuros baseado em dados históricos
- 📊 Buscar dados em tempo real do Yahoo Finance
- 🔍 Calcular indicadores técnicos (RSI, MACD)
- 📉 Fornecer análises de tendência
- 🖥️ Dashboard interativo para visualização

### Contexto do Tech Challenge

O projeto foi desenvolvido como parte da **Fase 4 do Tech Challenge FIAP**, com foco em:

1. **Deploy de modelo de ML** em ambiente de produção
2. **API RESTful** seguindo boas práticas
3. **Containerização** com Docker
4. **Monitoramento** e métricas de performance
5. **Escalabilidade** da solução

---

## 🏗️ Arquitetura

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLIENTE                                  │
│                    (Browser/Aplicação)                          │
└─────────────────────────┬───────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                      NGINX (Frontend)                            │
│                     Container: porta 3000                        │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │  • HTML5 + CSS3 + JavaScript                            │    │
│  │  • Chart.js para gráficos                               │    │
│  │  • Interface responsiva                                 │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────┬───────────────────────────────────────┘
                          │ HTTP/REST
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FastAPI (Backend)                             │
│                   Container: porta 8000                          │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │  • Endpoints RESTful                                    │    │
│  │  • Validação com Pydantic                               │    │
│  │  • CORS configurado                                     │    │
│  │  • Middleware de métricas                               │    │
│  └─────────────────────────────────────────────────────────┘    │
│                          │                                       │
│  ┌───────────────────────┼───────────────────────────────────┐  │
│  │                       ▼                                    │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐   │  │
│  │  │ Modelo LSTM │  │  Scalers    │  │ MetricsCollector│   │  │
│  │  │ Bidirecion. │  │ (MinMax)    │  │   (Prometheus)  │   │  │
│  │  └─────────────┘  └─────────────┘  └─────────────────┘   │  │
│  └───────────────────────────────────────────────────────────┘  │
└─────────────────────────┬───────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Yahoo Finance API                             │
│                  (Dados em Tempo Real)                          │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🛠️ Tecnologias

### Backend
| Tecnologia | Versão | Descrição |
|------------|--------|-----------|
| Python | 3.12 | Linguagem principal |
| FastAPI | 0.115+ | Framework web assíncrono |
| TensorFlow | 2.x | Framework de Deep Learning |
| Keras | Integrado | API de alto nível para redes neurais |
| Pandas | 2.x | Manipulação de dados |
| NumPy | <2.0 | Computação numérica |
| scikit-learn | 1.x | Pré-processamento |
| yfinance | 0.2.x | Dados do Yahoo Finance |
| Pydantic | 2.x | Validação de dados |
| Uvicorn | 0.30+ | Servidor ASGI |
| psutil | 5.x | Métricas de sistema |

### Frontend
| Tecnologia | Descrição |
|------------|-----------|
| HTML5 | Estrutura semântica |
| CSS3 | Estilização moderna (dark theme) |
| JavaScript ES6+ | Interatividade |
| Chart.js | Gráficos interativos |

### Infraestrutura
| Tecnologia | Descrição |
|------------|-----------|
| Docker | Containerização |
| Docker Compose | Orquestração |
| Nginx | Servidor web para frontend |

---

## ✨ Funcionalidades

### 🔮 Previsão de Preços
- Previsão de 1 a 30 dias no futuro
- Suporte a múltiplos tickers brasileiros
- Cálculo automático de indicadores técnicos

### 📡 Dados em Tempo Real
- Integração com Yahoo Finance
- Busca automática de histórico
- Previsão com dados atualizados

### 📊 Indicadores Técnicos
- **RSI (14 períodos)**: Índice de Força Relativa
- **MACD**: Convergência/Divergência de Médias Móveis
- **Retornos**: Variação percentual diária

### 🖥️ Dashboard Interativo
- Visualização de previsões em gráficos
- Cards com métricas principais
- Interface responsiva (mobile-friendly)

### 📈 Monitoramento
- Métricas em tempo real
- Formato Prometheus compatível
- Dashboard de monitoramento integrado
- Histórico de requisições

---

## 🚀 Instalação

### Pré-requisitos

- Docker e Docker Compose instalados
- Git

### Instalação Rápida (Docker)

```bash
# Clonar o repositório
git clone https://github.com/CamelCaseJr/API-de-Previs-o-de-Pre-os---PETR4-Tech-Challenge-FIAP.git
cd API-de-Previs-o-de-Pre-os---PETR4-Tech-Challenge-FIAP

# Executar a aplicação
./iniciar.sh
```

O script irá:
1. ✅ Construir as imagens Docker
2. ✅ Iniciar os containers
3. ✅ Aguardar a API ficar pronta
4. ✅ Abrir o navegador automaticamente

### Instalação Manual (Desenvolvimento)

```bash
# Criar ambiente virtual
python3 -m venv .venv
source .venv/bin/activate

# Instalar dependências
pip install -r requirements.txt

# Iniciar a API
cd src && python app.py

# Em outro terminal, iniciar o frontend
cd frontend && python3 -m http.server 3000
```

---

## 📖 Uso

### Iniciar a Aplicação

```bash
# Com Docker (recomendado)
./iniciar.sh

# Ou manualmente com Docker Compose
docker compose up -d
```

### Parar a Aplicação

```bash
./parar.sh

# Ou
docker compose down
```

### Acessar os Serviços

| Serviço | URL |
|---------|-----|
| 🌐 Frontend | http://localhost:3000 |
| 🔌 API | http://localhost:8000 |
| 📚 Documentação (Swagger) | http://localhost:8000/docs |
| 📚 Documentação (ReDoc) | http://localhost:8000/redoc |
| 📊 Monitoramento | http://localhost:8000/monitoring/dashboard |
| 📈 Métricas Prometheus | http://localhost:8000/monitoring/prometheus |

---

## 🔌 API Endpoints

### Raiz e Sistema

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| GET | `/` | Informações da API |
| GET | `/health` | Status de saúde |
| GET | `/model/info` | Informações do modelo |

### Previsão

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| POST | `/predict` | Previsão para 1 dia |
| POST | `/predict/multiple` | Previsão para múltiplos dias |
| POST | `/indicators` | Calcular indicadores técnicos |

### Dados de Mercado (Tempo Real)

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| GET | `/stock/prices/{ticker}` | Buscar preços históricos |
| GET | `/stock/predict/{ticker}` | Buscar e prever automaticamente |

### Monitoramento

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| GET | `/monitoring/metrics` | Resumo de métricas |
| GET | `/monitoring/endpoints` | Estatísticas por endpoint |
| GET | `/monitoring/resources` | Uso de CPU/memória |
| GET | `/monitoring/prometheus` | Métricas formato Prometheus |
| GET | `/monitoring/dashboard` | Dashboard visual |

### Exemplos de Requisições

#### Previsão com Dados Manuais

```bash
curl -X POST "http://localhost:8000/predict" \
  -H "Content-Type: application/json" \
  -d '{
    "prices": [35.50, 36.20, 35.80, 37.10, 36.90, ...],
    "ticker": "PETR4"
  }'
```

#### Previsão Automática (Tempo Real)

```bash
curl "http://localhost:8000/stock/predict/PETR4?days_forecast=5"
```

#### Buscar Dados Históricos

```bash
curl "http://localhost:8000/stock/prices/PETR4?days=100"
```

---

## 🧠 Modelo de Machine Learning

### Arquitetura

```
┌────────────────────────────────────────────────────┐
│                  Input Layer                        │
│              Shape: (60, 3)                         │
│       [Return, RSI_14, MACD_Histogram]             │
└────────────────────────┬───────────────────────────┘
                         │
                         ▼
┌────────────────────────────────────────────────────┐
│           Bidirectional LSTM Layer                  │
│                 128 units                           │
│          return_sequences=True                      │
└────────────────────────┬───────────────────────────┘
                         │
                         ▼
┌────────────────────────────────────────────────────┐
│              Dropout Layer (0.2)                    │
└────────────────────────┬───────────────────────────┘
                         │
                         ▼
┌────────────────────────────────────────────────────┐
│           Bidirectional LSTM Layer                  │
│                  64 units                           │
│         return_sequences=False                      │
└────────────────────────┬───────────────────────────┘
                         │
                         ▼
┌────────────────────────────────────────────────────┐
│              Dropout Layer (0.2)                    │
└────────────────────────┬───────────────────────────┘
                         │
                         ▼
┌────────────────────────────────────────────────────┐
│               Dense Layer (32)                      │
│              Activation: ReLU                       │
└────────────────────────┬───────────────────────────┘
                         │
                         ▼
┌────────────────────────────────────────────────────┐
│              Output Layer (1)                       │
│         Predicted Return (normalized)               │
└────────────────────────────────────────────────────┘
```

### Features de Entrada

| Feature | Descrição | Cálculo |
|---------|-----------|---------|
| Return | Retorno diário | (P_t - P_{t-1}) / P_{t-1} |
| RSI_14 | Índice de Força Relativa | 100 - (100 / (1 + RS)) |
| MACD_Hist | Histograma MACD | MACD_line - Signal_line |

### Normalização

- **Método**: MinMaxScaler (-1 a 1)
- **Janela temporal**: 60 dias
- **Scalers salvos**: `scaler_features_retornos.pkl`, `scaler_target_retornos.pkl`

### Treinamento

- **Dados**: PETR4.SA (2010-2024)
- **Split**: 80% treino / 20% validação
- **Otimizador**: Adam
- **Loss**: MSE (Mean Squared Error)
- **Epochs**: 100 com Early Stopping

---

## 📊 Monitoramento

### Métricas Coletadas

| Métrica | Descrição |
|---------|-----------|
| `api_uptime_seconds` | Tempo de atividade |
| `api_requests_total` | Total de requisições |
| `api_predictions_total` | Total de previsões |
| `api_errors_total` | Total de erros |
| `api_response_time_ms` | Tempo médio de resposta |
| `api_prediction_time_ms` | Tempo médio de previsão |
| `api_cpu_percent` | Uso de CPU |
| `api_memory_mb` | Uso de memória |

### Dashboard de Monitoramento

Acesse `http://localhost:8000/monitoring/dashboard` para visualizar:

- 📈 Gráficos de performance em tempo real
- 📊 Estatísticas por endpoint
- 💻 Uso de recursos do sistema
- ⏱️ Histórico de requisições

### Integração com Prometheus/Grafana

```yaml
# prometheus.yml
scrape_configs:
  - job_name: 'petr4-api'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/monitoring/prometheus'
```

---

## 📁 Estrutura do Projeto

```
tech-challenge-fase4/
├── 📂 src/
│   ├── app.py              # API FastAPI principal
│   └── teste_api.py        # Script de testes
│
├── 📂 models/
│   ├── modelo_petrobras_retornos.h5    # Modelo LSTM treinado
│   ├── scaler_features_retornos.pkl    # Scaler das features
│   └── scaler_target_retornos.pkl      # Scaler do target
│
├── 📂 frontend/
│   ├── index.html          # Página principal
│   ├── styles.css          # Estilos CSS
│   └── app.js              # JavaScript
│
├── 📂 notebooks/
│   └── 01_coleta_e_analise.ipynb  # Notebook de análise
│
├── 📂 docs/
│   └── images/             # Imagens da documentação
│
├── 🐳 Dockerfile           # Imagem Docker da API
├── 🐳 docker-compose.yml   # Orquestração dos serviços
├── 🌐 nginx.conf           # Configuração do Nginx
│
├── 🚀 iniciar.sh           # Script para iniciar
├── 🛑 parar.sh             # Script para parar
├── 🖥️ PETR4-Previsao.desktop  # Atalho desktop Linux
│
├── 📋 requirements.txt     # Dependências Python
├── 📖 README.md            # Este arquivo
└── 📄 LICENSE              # Licença MIT
```

---

## 🧪 Testes

### Executar Testes da API

```bash
# Com a API rodando
python src/teste_api.py
```

### Testar Endpoints Manualmente

```bash
# Health check
curl http://localhost:8000/health

# Informações do modelo
curl http://localhost:8000/model/info

# Previsão automática
curl "http://localhost:8000/stock/predict/PETR4?days_forecast=5"
```

---

## 🤝 Contribuição

1. Faça um Fork do projeto
2. Crie uma branch para sua feature (`git checkout -b feature/NovaFeature`)
3. Commit suas mudanças (`git commit -m 'Add: Nova feature'`)
4. Push para a branch (`git push origin feature/NovaFeature`)
5. Abra um Pull Request

---

## 📝 Licença

Este projeto está sob a licença MIT. Veja o arquivo [LICENSE](LICENSE) para mais detalhes.

---

## 👥 Autores

- **Tech Challenge FIAP - Fase 4**
- Desenvolvido como projeto acadêmico

---

## ⚠️ Aviso Legal

> **IMPORTANTE**: Este sistema é apenas para fins educacionais e de demonstração. As previsões geradas pelo modelo **NÃO constituem recomendação de investimento**. O mercado financeiro envolve riscos e decisões de investimento devem ser tomadas com auxílio de profissionais qualificados.

---

## 📞 Suporte

- 📧 Abra uma [Issue](https://github.com/CamelCaseJr/API-de-Previs-o-de-Pre-os---PETR4-Tech-Challenge-FIAP/issues)
- 📚 Consulte a [Documentação da API](http://localhost:8000/docs)

---

<div align="center">

**🛢️ PETR4 Price Prediction API**

Feito com ❤️ para o Tech Challenge FIAP

</div>
