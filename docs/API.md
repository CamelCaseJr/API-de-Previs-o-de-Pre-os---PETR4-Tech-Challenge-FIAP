# 📚 Documentação da API

## Visão Geral

A API de Previsão de Preços PETR4 é uma aplicação RESTful desenvolvida com FastAPI que utiliza um modelo de Machine Learning (LSTM Bidirecional) para prever preços futuros de ações.

## Base URL

```
http://localhost:8000
```

## Autenticação

Atualmente a API não requer autenticação. Em ambiente de produção, recomenda-se implementar:
- API Keys
- OAuth 2.0
- JWT Tokens

## Formato de Resposta

Todas as respostas são em formato JSON com encoding UTF-8.

### Resposta de Sucesso

```json
{
  "status": "success",
  "data": { ... }
}
```

### Resposta de Erro

```json
{
  "detail": "Descrição do erro"
}
```

## Códigos de Status HTTP

| Código | Descrição |
|--------|-----------|
| 200 | Sucesso |
| 400 | Requisição inválida |
| 404 | Recurso não encontrado |
| 422 | Erro de validação |
| 500 | Erro interno do servidor |

---

## Endpoints

### 1. Raiz

#### GET /

Retorna informações básicas da API.

**Resposta:**
```json
{
  "message": "API de Previsão de Preços - PETR4",
  "version": "2.1.0",
  "docs": "/docs",
  "health": "/health"
}
```

---

### 2. Health Check

#### GET /health

Verifica o status de saúde da API.

**Resposta:**
```json
{
  "status": "healthy",
  "model_loaded": true,
  "timestamp": "2026-01-09T10:30:00.000000"
}
```

---

### 3. Informações do Modelo

#### GET /model/info

Retorna detalhes sobre o modelo de ML utilizado.

**Resposta:**
```json
{
  "nome": "LSTM Bidirecional - Previsão de Retornos PETR4",
  "arquitetura": "Bidirectional LSTM (128) -> Dropout -> Bidirectional LSTM (64) -> Dense (32) -> Output (1)",
  "janela_temporal": 60,
  "features": ["Return", "RSI_14", "MACD_Hist"],
  "dados_treinamento": "PETR4.SA (2010-2024)",
  "normalizacao": "MinMaxScaler (-1, 1)"
}
```

---

### 4. Previsão Simples

#### POST /predict

Realiza previsão de preço para o próximo dia.

**Request Body:**
```json
{
  "prices": [35.50, 36.20, 35.80, ...],  // mínimo 80 valores
  "ticker": "PETR4"  // opcional
}
```

**Resposta:**
```json
{
  "ticker": "PETR4",
  "ultimo_preco_real": 33.90,
  "retorno_previsto": 0.0045,
  "retorno_previsto_pct": "0.45%",
  "preco_previsto_amanha": 34.05,
  "variacao_prevista_pct": "+0.45%",
  "indicadores": {
    "rsi_14": 45.23,
    "macd_histogram": 0.0234
  },
  "confianca": "Média",
  "timestamp": "2026-01-09T10:30:00.000000"
}
```

---

### 5. Previsão Múltipla

#### POST /predict/multiple

Realiza previsão para múltiplos dias.

**Query Parameters:**
- `days` (int): Número de dias para prever (1-30, default: 5)

**Request Body:**
```json
{
  "prices": [35.50, 36.20, 35.80, ...],
  "ticker": "PETR4"
}
```

**Resposta:**
```json
{
  "ticker": "PETR4",
  "ultimo_preco_real": 33.90,
  "previsoes": [
    {
      "dia": 1,
      "retorno_previsto_pct": "0.45%",
      "preco_previsto": 34.05,
      "variacao_pct": "+0.45%"
    },
    {
      "dia": 2,
      "retorno_previsto_pct": "0.32%",
      "preco_previsto": 34.16,
      "variacao_pct": "+0.77%"
    }
  ],
  "variacao_total_pct": "+2.15%",
  "timestamp": "2026-01-09T10:30:00.000000"
}
```

---

### 6. Indicadores Técnicos

#### POST /indicators

Calcula indicadores técnicos para os dados fornecidos.

**Request Body:**
```json
{
  "prices": [35.50, 36.20, 35.80, ...],
  "ticker": "PETR4"
}
```

**Resposta:**
```json
{
  "ticker": "PETR4",
  "ultimo_preco": 33.90,
  "rsi_14": 45.23,
  "macd_line": 0.1234,
  "macd_signal": 0.1000,
  "macd_histogram": 0.0234,
  "retorno_ultimo_dia": "-0.58%",
  "media_retornos_5d": "0.12%",
  "volatilidade_20d": "2.34%",
  "tendencia": "Neutro",
  "timestamp": "2026-01-09T10:30:00.000000"
}
```

---

### 7. Buscar Preços em Tempo Real

#### GET /stock/prices/{ticker}

Busca dados históricos de preços diretamente do Yahoo Finance.

**Path Parameters:**
- `ticker` (string): Código da ação (ex: PETR4, VALE3)

**Query Parameters:**
- `days` (int): Número de dias de histórico (60-365, default: 100)

**Resposta:**
```json
{
  "ticker": "PETR4.SA",
  "company_name": "Petróleo Brasileiro S.A. - Petrobras",
  "current_price": 33.90,
  "currency": "BRL",
  "historical_prices": [32.50, 33.10, 32.80, ...],
  "dates": ["2025-09-01", "2025-09-02", ...],
  "period_days": 100,
  "data_source": "Yahoo Finance",
  "last_update": "2026-01-09T10:30:00.000000"
}
```

---

### 8. Previsão Automática

#### GET /stock/predict/{ticker}

Busca dados em tempo real e realiza previsão automaticamente.

**Path Parameters:**
- `ticker` (string): Código da ação

**Query Parameters:**
- `days_history` (int): Dias de histórico para análise (60-365, default: 100)
- `days_forecast` (int): Dias para prever (1-30, default: 1)

**Resposta:**
```json
{
  "ticker": "PETR4.SA",
  "company_name": "Petróleo Brasileiro S.A. - Petrobras",
  "data_source": "Yahoo Finance (tempo real)",
  "last_update": "2026-01-09T10:30:00.000000",
  "current_price": 33.90,
  "historical_data": {
    "days_used": 100,
    "min_price": 28.50,
    "max_price": 38.20,
    "avg_price": 33.15,
    "last_prices": [33.20, 33.45, 33.80, 33.90, ...]
  },
  "predictions": {
    "days_forecast": 5,
    "predicted_returns": [0.45, 0.32, -0.15, 0.28, 0.18],
    "predicted_prices": [34.05, 34.16, 34.11, 34.20, 34.26],
    "final_predicted_price": 34.26,
    "total_return_percent": 1.06
  },
  "indicators": {
    "last_rsi": 45.23,
    "last_macd_hist": 0.0234,
    "trend": "alta"
  },
  "model_info": {
    "prediction_time_ms": 125.5,
    "model_type": "LSTM Bidirectional",
    "features_used": ["Return", "RSI_14", "MACD_Hist"]
  }
}
```

---

### 9. Métricas de Monitoramento

#### GET /monitoring/metrics

Retorna resumo das métricas de performance.

**Resposta:**
```json
{
  "uptime_seconds": 3600.5,
  "uptime_formatted": "1h 0m 0s",
  "total_requests": 1250,
  "total_predictions": 456,
  "total_errors": 12,
  "error_rate_percent": 0.96,
  "avg_response_time_ms": 45.2,
  "avg_prediction_time_ms": 125.5,
  "requests_per_minute": 20.8,
  "current_cpu_percent": 15.5,
  "current_memory_mb": 512.3
}
```

#### GET /monitoring/prometheus

Retorna métricas em formato Prometheus.

```
# HELP api_uptime_seconds Tempo de atividade da API em segundos
# TYPE api_uptime_seconds gauge
api_uptime_seconds 3600.5

# HELP api_requests_total Total de requisições processadas
# TYPE api_requests_total counter
api_requests_total 1250
...
```

---

## Exemplos de Uso

### Python

```python
import requests

# Previsão automática
response = requests.get(
    "http://localhost:8000/stock/predict/PETR4",
    params={"days_forecast": 5}
)
data = response.json()
print(f"Preço previsto: R$ {data['predictions']['final_predicted_price']}")
```

### JavaScript

```javascript
// Previsão automática
fetch('http://localhost:8000/stock/predict/PETR4?days_forecast=5')
  .then(response => response.json())
  .then(data => {
    console.log(`Preço previsto: R$ ${data.predictions.final_predicted_price}`);
  });
```

### cURL

```bash
# Health check
curl http://localhost:8000/health

# Previsão automática
curl "http://localhost:8000/stock/predict/PETR4?days_forecast=5"

# Previsão com dados manuais
curl -X POST "http://localhost:8000/predict" \
  -H "Content-Type: application/json" \
  -d '{"prices": [35.5, 36.2, 35.8, ...], "ticker": "PETR4"}'
```

---

## Rate Limiting

Atualmente não há rate limiting implementado. Para produção, recomenda-se:
- 100 requisições por minuto por IP
- 1000 requisições por hora por IP

## Versionamento

A API segue o versionamento semântico (SemVer):
- **Versão atual**: 2.1.0
- **Formato**: MAJOR.MINOR.PATCH

## Changelog

### v2.1.0
- Adicionados endpoints de dados em tempo real
- Integração com Yahoo Finance
- Dashboard de monitoramento

### v2.0.0
- Migração para FastAPI
- Sistema de métricas
- Novo modelo LSTM Bidirecional

### v1.0.0
- Versão inicial com Flask
