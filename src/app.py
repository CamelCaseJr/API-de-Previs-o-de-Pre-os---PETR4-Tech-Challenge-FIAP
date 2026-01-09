"""
API RESTful para Previsão de Preços de Ações - Tech Challenge Fase 4
Utiliza modelo LSTM treinado para prever preços futuros baseado em dados históricos
Inclui monitoramento de performance e métricas
"""

import uvicorn
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from collections import deque
from contextlib import asynccontextmanager
import numpy as np
import pandas as pd
import joblib
import time
import threading
import psutil
import os
import yfinance as yf
from tensorflow.keras.models import load_model

# --- CONFIGURAÇÃO DOS CAMINHOS ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(BASE_DIR, 'models')

MODEL_PATH = os.path.join(MODELS_DIR, 'modelo_petrobras_retornos.h5')
SCALER_FEAT_PATH = os.path.join(MODELS_DIR, 'scaler_features_retornos.pkl')
SCALER_TARGET_PATH = os.path.join(MODELS_DIR, 'scaler_target_retornos.pkl')

# Verificar arquivos
for path, nome in [(MODEL_PATH, "Modelo"), (SCALER_FEAT_PATH, "Scaler Features"), (SCALER_TARGET_PATH, "Scaler Target")]:
    if not os.path.exists(path):
        raise RuntimeError(f"Erro crítico: {nome} não encontrado em {path}")

print(f"Carregando modelo de: {MODEL_PATH}")
model = load_model(MODEL_PATH)
scaler_features = joblib.load(SCALER_FEAT_PATH)
scaler_target = joblib.load(SCALER_TARGET_PATH)


# ========================================
# SISTEMA DE MONITORAMENTO
# ========================================

class MetricsCollector:
    """Coletor de métricas de performance da API"""
    
    def __init__(self, max_history: int = 1000):
        self.start_time = datetime.now()
        self.max_history = max_history
        
        # Contadores
        self.total_requests = 0
        self.total_predictions = 0
        self.total_errors = 0
        
        # Métricas por endpoint
        self.endpoint_metrics = {}
        
        # Histórico de tempos de resposta (últimas N requisições)
        self.response_times = deque(maxlen=max_history)
        self.prediction_times = deque(maxlen=max_history)
        
        # Histórico de uso de recursos
        self.cpu_history = deque(maxlen=100)
        self.memory_history = deque(maxlen=100)
        
        # Lock para thread safety
        self._lock = threading.Lock()
        
        # Iniciar coleta de recursos em background
        self._start_resource_monitor()
    
    def _start_resource_monitor(self):
        """Inicia monitoramento de recursos em background"""
        def monitor():
            while True:
                with self._lock:
                    self.cpu_history.append({
                        "timestamp": datetime.now().isoformat(),
                        "value": psutil.cpu_percent()
                    })
                    self.memory_history.append({
                        "timestamp": datetime.now().isoformat(),
                        "value": psutil.Process().memory_info().rss / 1024 / 1024  # MB
                    })
                time.sleep(5)  # Coletar a cada 5 segundos
        
        thread = threading.Thread(target=monitor, daemon=True)
        thread.start()
    
    def record_request(self, endpoint: str, response_time: float, status_code: int):
        """Registra uma requisição"""
        with self._lock:
            self.total_requests += 1
            self.response_times.append({
                "timestamp": datetime.now().isoformat(),
                "endpoint": endpoint,
                "response_time_ms": response_time * 1000,
                "status_code": status_code
            })
            
            if status_code >= 400:
                self.total_errors += 1
            
            # Métricas por endpoint
            if endpoint not in self.endpoint_metrics:
                self.endpoint_metrics[endpoint] = {
                    "count": 0,
                    "total_time": 0,
                    "min_time": float('inf'),
                    "max_time": 0,
                    "errors": 0
                }
            
            metrics = self.endpoint_metrics[endpoint]
            metrics["count"] += 1
            metrics["total_time"] += response_time
            metrics["min_time"] = min(metrics["min_time"], response_time)
            metrics["max_time"] = max(metrics["max_time"], response_time)
            if status_code >= 400:
                metrics["errors"] += 1
    
    def record_prediction(self, prediction_time: float):
        """Registra tempo de uma previsão do modelo"""
        with self._lock:
            self.total_predictions += 1
            self.prediction_times.append({
                "timestamp": datetime.now().isoformat(),
                "prediction_time_ms": prediction_time * 1000
            })
    
    def get_summary(self) -> dict:
        """Retorna resumo das métricas"""
        with self._lock:
            uptime = (datetime.now() - self.start_time).total_seconds()
            
            # Calcular médias de tempo de resposta
            recent_times = [r["response_time_ms"] for r in list(self.response_times)[-100:]]
            avg_response_time = sum(recent_times) / len(recent_times) if recent_times else 0
            
            # Calcular médias de tempo de previsão
            recent_pred_times = [p["prediction_time_ms"] for p in list(self.prediction_times)[-100:]]
            avg_prediction_time = sum(recent_pred_times) / len(recent_pred_times) if recent_pred_times else 0
            
            # Recursos atuais
            current_cpu = self.cpu_history[-1]["value"] if self.cpu_history else 0
            current_memory = self.memory_history[-1]["value"] if self.memory_history else 0
            
            return {
                "uptime_seconds": round(uptime, 2),
                "uptime_formatted": self._format_uptime(uptime),
                "total_requests": self.total_requests,
                "total_predictions": self.total_predictions,
                "total_errors": self.total_errors,
                "error_rate_percent": round((self.total_errors / self.total_requests * 100) if self.total_requests > 0 else 0, 2),
                "requests_per_minute": round(self.total_requests / (uptime / 60) if uptime > 0 else 0, 2),
                "avg_response_time_ms": round(avg_response_time, 2),
                "avg_prediction_time_ms": round(avg_prediction_time, 2),
                "current_cpu_percent": current_cpu,
                "current_memory_mb": round(current_memory, 2),
                "timestamp": datetime.now().isoformat()
            }
    
    def get_endpoint_stats(self) -> dict:
        """Retorna estatísticas por endpoint"""
        with self._lock:
            stats = {}
            for endpoint, metrics in self.endpoint_metrics.items():
                avg_time = metrics["total_time"] / metrics["count"] if metrics["count"] > 0 else 0
                stats[endpoint] = {
                    "total_requests": metrics["count"],
                    "avg_response_time_ms": round(avg_time * 1000, 2),
                    "min_response_time_ms": round(metrics["min_time"] * 1000, 2) if metrics["min_time"] != float('inf') else 0,
                    "max_response_time_ms": round(metrics["max_time"] * 1000, 2),
                    "error_count": metrics["errors"],
                    "error_rate_percent": round((metrics["errors"] / metrics["count"] * 100) if metrics["count"] > 0 else 0, 2)
                }
            return stats
    
    def get_resource_history(self) -> dict:
        """Retorna histórico de uso de recursos"""
        with self._lock:
            return {
                "cpu": list(self.cpu_history),
                "memory": list(self.memory_history)
            }
    
    def get_response_time_history(self) -> list:
        """Retorna histórico de tempos de resposta"""
        with self._lock:
            return list(self.response_times)
    
    @staticmethod
    def _format_uptime(seconds: float) -> str:
        """Formata uptime em formato legível"""
        days = int(seconds // 86400)
        hours = int((seconds % 86400) // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        
        parts = []
        if days > 0:
            parts.append(f"{days}d")
        if hours > 0:
            parts.append(f"{hours}h")
        if minutes > 0:
            parts.append(f"{minutes}m")
        parts.append(f"{secs}s")
        
        return " ".join(parts)


# Instância global do coletor de métricas
metrics = MetricsCollector()

# --- CONFIGURAÇÃO DA API ---
app = FastAPI(
    title="API de Previsão de Preços - Petrobras (PETR4)",
    description="""
## API RESTful para Previsão de Preços de Ações

Esta API utiliza um modelo de **Deep Learning (LSTM Bidirecional)** treinado com dados históricos 
da Petrobras (PETR4) para prever preços futuros.

### Características do Modelo:
- **Arquitetura**: LSTM Bidirecional com Dropout
- **Features**: Retorno, RSI (14 períodos), MACD Histogram
- **Janela Temporal**: 60 dias

### Monitoramento:
- **Dashboard**: `/monitoring/dashboard` - Dashboard visual de métricas
- **Métricas**: `/monitoring/metrics` - Métricas em formato JSON
- **Prometheus**: `/monitoring/prometheus` - Métricas em formato Prometheus

### Como usar:
1. Forneça pelo menos **80 dias** de preços históricos de fechamento
2. A API calculará automaticamente os indicadores técnicos
3. Retornará a previsão para o próximo dia
    """,
    version="2.1.0",
    contact={
        "name": "Tech Challenge - FIAP",
        "email": "suporte@exemplo.com"
    },
    license_info={
        "name": "MIT",
    }
)

# Configurar CORS para permitir requisições de qualquer origem
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Middleware para medir tempo de resposta
@app.middleware("http")
async def monitor_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    
    # Registrar métricas (exceto endpoints de monitoramento para evitar recursão)
    if not request.url.path.startswith("/monitoring"):
        metrics.record_request(
            endpoint=request.url.path,
            response_time=process_time,
            status_code=response.status_code
        )
    
    # Adicionar header com tempo de processamento
    response.headers["X-Process-Time"] = f"{process_time:.4f}"
    return response

# --- MODELOS PYDANTIC (SCHEMAS) ---

class StockPricesInput(BaseModel):
    """Schema para entrada de preços históricos"""
    prices: list[float] = Field(
        ...,
        min_length=80,
        description="Lista de preços de fechamento históricos (mínimo 80 dias)",
        examples=[[35.50, 36.20, 35.80, 37.10, 36.90]]
    )
    ticker: Optional[str] = Field(
        default="PETR4",
        description="Código do ativo (para referência)"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "prices": [35.50, 36.20, 35.80, 37.10, 36.90] + [36.0] * 75,
                "ticker": "PETR4"
            }
        }


class PredictionResponse(BaseModel):
    """Schema para resposta de previsão"""
    ticker: str = Field(..., description="Código do ativo")
    ultimo_preco_real: float = Field(..., description="Último preço de fechamento fornecido")
    variacao_prevista_pct: str = Field(..., description="Variação percentual prevista")
    preco_previsto_amanha: float = Field(..., description="Preço previsto para o próximo dia")
    timestamp: str = Field(..., description="Data/hora da previsão")
    confianca: str = Field(..., description="Indicador de confiança da previsão")


class MultiplePredictionResponse(BaseModel):
    """Schema para resposta de múltiplas previsões"""
    ticker: str
    previsoes: list[dict]
    ultimo_preco_real: float
    preco_final_previsto: float
    variacao_total_pct: str
    timestamp: str


class IndicatorsResponse(BaseModel):
    """Schema para resposta de indicadores técnicos"""
    ticker: str
    ultimo_preco: float
    rsi_14: float
    macd_histogram: float
    retorno_ultimo_dia: float
    media_retornos_5d: float
    timestamp: str


class HealthResponse(BaseModel):
    """Schema para resposta de health check"""
    status: str
    modelo_carregado: bool
    versao: str
    timestamp: str


class ModelInfoResponse(BaseModel):
    """Schema para informações do modelo"""
    nome: str
    versao: str
    arquitetura: str
    features: list[str]
    janela_temporal: int
    dados_treinamento: str
    metricas: dict


class MetricsSummaryResponse(BaseModel):
    """Schema para resumo de métricas"""
    uptime_seconds: float
    uptime_formatted: str
    total_requests: int
    total_predictions: int
    total_errors: int
    error_rate_percent: float
    requests_per_minute: float
    avg_response_time_ms: float
    avg_prediction_time_ms: float
    current_cpu_percent: float
    current_memory_mb: float
    timestamp: str


# --- FUNÇÕES AUXILIARES ---

def calculate_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Calcula indicadores técnicos: Retorno, RSI e MACD"""
    df = df.copy()
    
    # Retorno percentual
    df['Return'] = df['Close'].pct_change()

    # RSI (Relative Strength Index) - 14 períodos
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI_14'] = 100 - (100 / (1 + rs))

    # MACD (Moving Average Convergence Divergence)
    ema_12 = df['Close'].ewm(span=12, adjust=False, min_periods=12).mean()
    ema_26 = df['Close'].ewm(span=26, adjust=False, min_periods=26).mean()
    macd = ema_12 - ema_26
    signal = macd.ewm(span=9, adjust=False, min_periods=9).mean()
    df['MACD_Hist'] = macd - signal

    return df


def get_confidence_level(predicted_return: float) -> str:
    """Determina o nível de confiança baseado na magnitude da variação"""
    abs_return = abs(predicted_return)
    if abs_return < 0.01:
        return "Alta - Variação pequena esperada"
    elif abs_return < 0.03:
        return "Média - Variação moderada esperada"
    else:
        return "Baixa - Variação significativa (maior incerteza)"


# --- ENDPOINTS DA API ---

@app.get("/", tags=["Root"])
def root():
    """Endpoint raiz com informações básicas da API"""
    return {
        "mensagem": "API de Previsão de Preços - Petrobras (PETR4)",
        "versao": "2.0.0",
        "documentacao": "/docs",
        "endpoints": {
            "previsao_simples": "POST /predict",
            "previsao_multipla": "POST /predict/multiple",
            "indicadores": "POST /indicators",
            "saude": "GET /health",
            "modelo_info": "GET /model/info"
        }
    }


@app.get("/health", response_model=HealthResponse, tags=["Sistema"])
def health_check():
    """Verifica se a API e o modelo estão funcionando corretamente"""
    return {
        "status": "healthy",
        "modelo_carregado": model is not None,
        "versao": "2.1.0",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/model/info", response_model=ModelInfoResponse, tags=["Modelo"])
def model_info():
    """Retorna informações detalhadas sobre o modelo de previsão"""
    return {
        "nome": "LSTM Bidirecional - Previsão de Retornos",
        "versao": "2.0",
        "arquitetura": "Bidirectional LSTM (100 units) + Dropout (0.2) + Dense",
        "features": ["Return (Retorno %)", "RSI_14 (Índice de Força Relativa)", "MACD_Hist (Histograma MACD)"],
        "janela_temporal": 60,
        "dados_treinamento": "PETR4.SA - 2015 a 2023",
        "metricas": {
            "tipo_erro": "RMSE",
            "normalizacao": "MinMaxScaler (-1 a 1)"
        }
    }


# ========================================
# ENDPOINTS DE MONITORAMENTO
# ========================================

@app.get("/monitoring/metrics", response_model=MetricsSummaryResponse, tags=["Monitoramento"])
def get_metrics():
    """Retorna métricas de performance da API em formato JSON"""
    return metrics.get_summary()


@app.get("/monitoring/endpoints", tags=["Monitoramento"])
def get_endpoint_stats():
    """Retorna estatísticas detalhadas por endpoint"""
    return metrics.get_endpoint_stats()


@app.get("/monitoring/resources", tags=["Monitoramento"])
def get_resource_usage():
    """Retorna histórico de uso de CPU e memória"""
    return metrics.get_resource_history()


@app.get("/monitoring/history", tags=["Monitoramento"])
def get_response_history(limit: int = Query(default=100, ge=1, le=1000)):
    """Retorna histórico de tempos de resposta"""
    history = metrics.get_response_time_history()
    return history[-limit:]


@app.get("/monitoring/prometheus", tags=["Monitoramento"])
def prometheus_metrics():
    """Retorna métricas em formato Prometheus para integração com Grafana"""
    summary = metrics.get_summary()
    endpoint_stats = metrics.get_endpoint_stats()
    
    lines = [
        "# HELP api_uptime_seconds Tempo de atividade da API em segundos",
        "# TYPE api_uptime_seconds gauge",
        f"api_uptime_seconds {summary['uptime_seconds']}",
        "",
        "# HELP api_requests_total Total de requisições processadas",
        "# TYPE api_requests_total counter",
        f"api_requests_total {summary['total_requests']}",
        "",
        "# HELP api_predictions_total Total de previsões realizadas",
        "# TYPE api_predictions_total counter",
        f"api_predictions_total {summary['total_predictions']}",
        "",
        "# HELP api_errors_total Total de erros",
        "# TYPE api_errors_total counter",
        f"api_errors_total {summary['total_errors']}",
        "",
        "# HELP api_error_rate_percent Taxa de erro em porcentagem",
        "# TYPE api_error_rate_percent gauge",
        f"api_error_rate_percent {summary['error_rate_percent']}",
        "",
        "# HELP api_response_time_ms Tempo médio de resposta em milissegundos",
        "# TYPE api_response_time_ms gauge",
        f"api_response_time_ms {summary['avg_response_time_ms']}",
        "",
        "# HELP api_prediction_time_ms Tempo médio de previsão do modelo em milissegundos",
        "# TYPE api_prediction_time_ms gauge",
        f"api_prediction_time_ms {summary['avg_prediction_time_ms']}",
        "",
        "# HELP api_cpu_percent Uso de CPU em porcentagem",
        "# TYPE api_cpu_percent gauge",
        f"api_cpu_percent {summary['current_cpu_percent']}",
        "",
        "# HELP api_memory_mb Uso de memória em MB",
        "# TYPE api_memory_mb gauge",
        f"api_memory_mb {summary['current_memory_mb']}",
        "",
        "# HELP api_requests_per_minute Requisições por minuto",
        "# TYPE api_requests_per_minute gauge",
        f"api_requests_per_minute {summary['requests_per_minute']}",
    ]
    
    # Métricas por endpoint
    lines.extend([
        "",
        "# HELP api_endpoint_requests Total de requisições por endpoint",
        "# TYPE api_endpoint_requests counter",
    ])
    for endpoint, stats in endpoint_stats.items():
        safe_endpoint = endpoint.replace("/", "_").replace("-", "_")
        lines.append(f'api_endpoint_requests{{endpoint="{endpoint}"}} {stats["total_requests"]}')
    
    lines.extend([
        "",
        "# HELP api_endpoint_response_time_ms Tempo médio de resposta por endpoint",
        "# TYPE api_endpoint_response_time_ms gauge",
    ])
    for endpoint, stats in endpoint_stats.items():
        lines.append(f'api_endpoint_response_time_ms{{endpoint="{endpoint}"}} {stats["avg_response_time_ms"]}')
    
    return "\n".join(lines)


# ========================= ENDPOINTS DE DADOS EM TEMPO REAL =========================

class StockDataResponse(BaseModel):
    """Resposta com dados de ações em tempo real"""
    ticker: str = Field(..., description="Código da ação")
    company_name: str = Field(..., description="Nome da empresa")
    current_price: float = Field(..., description="Preço atual")
    currency: str = Field(..., description="Moeda")
    historical_prices: list = Field(..., description="Lista de preços históricos de fechamento")
    dates: list = Field(..., description="Lista de datas correspondentes")
    period_days: int = Field(..., description="Número de dias do período")
    data_source: str = Field(..., description="Fonte dos dados")
    last_update: str = Field(..., description="Data/hora da última atualização")


@app.get("/stock/prices/{ticker}", response_model=StockDataResponse, tags=["Dados de Mercado"])
def get_stock_prices(
    ticker: str,
    days: int = Query(default=100, ge=60, le=365, description="Número de dias de histórico (mínimo 60)")
):
    """
    Busca dados em tempo real de uma ação na Yahoo Finance.
    
    - **ticker**: Código da ação (ex: PETR4.SA, VALE3.SA, ITUB4.SA)
    - **days**: Quantidade de dias de histórico (60-365)
    
    Retorna preços históricos de fechamento e informações da ação.
    """
    try:
        # Garantir que tickers brasileiros tenham .SA
        if not ticker.endswith('.SA') and not '.' in ticker:
            ticker = f"{ticker}.SA"
        
        # Buscar dados do Yahoo Finance
        stock = yf.Ticker(ticker)
        
        # Buscar histórico
        hist = stock.history(period=f"{days}d")
        
        if hist.empty:
            raise HTTPException(
                status_code=404,
                detail=f"Não foram encontrados dados para o ticker '{ticker}'. Verifique se o código está correto."
            )
        
        # Extrair informações da ação
        info = stock.info
        company_name = info.get('longName', info.get('shortName', ticker))
        currency = info.get('currency', 'BRL')
        current_price = info.get('currentPrice', info.get('regularMarketPrice', hist['Close'].iloc[-1]))
        
        # Preparar dados históricos
        historical_prices = hist['Close'].round(2).tolist()
        dates = [d.strftime('%Y-%m-%d') for d in hist.index]
        
        return StockDataResponse(
            ticker=ticker,
            company_name=company_name,
            current_price=round(float(current_price), 2),
            currency=currency,
            historical_prices=historical_prices,
            dates=dates,
            period_days=len(historical_prices),
            data_source="Yahoo Finance",
            last_update=datetime.now().isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao buscar dados da ação: {str(e)}"
        )


@app.get("/stock/predict/{ticker}", tags=["Dados de Mercado"])
def predict_from_ticker(
    ticker: str,
    days_history: int = Query(default=100, ge=60, le=365, description="Dias de histórico para usar"),
    days_forecast: int = Query(default=1, ge=1, le=30, description="Dias para prever")
):
    """
    Busca dados em tempo real e faz previsão automática.
    
    - **ticker**: Código da ação (ex: PETR4.SA)
    - **days_history**: Quantidade de dias de histórico para análise
    - **days_forecast**: Quantos dias prever no futuro
    
    Este endpoint combina a busca de dados reais com a previsão do modelo.
    """
    try:
        # Garantir sufixo brasileiro
        if not ticker.endswith('.SA') and not '.' in ticker:
            ticker = f"{ticker}.SA"
        
        # Buscar dados do Yahoo Finance
        stock = yf.Ticker(ticker)
        hist = stock.history(period=f"{days_history}d")
        
        if hist.empty or len(hist) < 60:
            raise HTTPException(
                status_code=400,
                detail=f"Dados insuficientes para '{ticker}'. São necessários pelo menos 60 dias de histórico."
            )
        
        # Informações da ação
        info = stock.info
        company_name = info.get('longName', info.get('shortName', ticker))
        
        # Preparar preços para previsão
        prices = hist['Close'].tolist()
        
        # Calcular indicadores
        close_series = pd.Series(prices)
        
        # Retornos
        returns = close_series.pct_change().fillna(0)
        
        # RSI
        delta = close_series.diff()
        gain = delta.where(delta > 0, 0).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        rsi = rsi.fillna(50)
        
        # MACD
        ema12 = close_series.ewm(span=12, adjust=False).mean()
        ema26 = close_series.ewm(span=26, adjust=False).mean()
        macd_line = ema12 - ema26
        signal_line = macd_line.ewm(span=9, adjust=False).mean()
        macd_hist = macd_line - signal_line
        macd_hist = macd_hist.fillna(0)
        
        # Preparar features (últimos 60 dias)
        features = np.column_stack([
            returns.values[-60:],
            rsi.values[-60:],
            macd_hist.values[-60:]
        ])
        
        # Normalizar features
        features_normalized = scaler_features.transform(features.reshape(-1, 3)).reshape(1, 60, 3)
        
        # Lista para armazenar previsões
        predictions = []
        current_input = features_normalized.copy()
        last_known_price = prices[-1]
        predicted_prices = [last_known_price]
        
        # Fazer previsões
        prediction_start = time.time()
        for day in range(days_forecast):
            pred = model.predict(current_input, verbose=0)
            predicted_return = scaler_target.inverse_transform(pred)[0][0]
            predictions.append(float(predicted_return))
            
            # Calcular preço previsto
            next_price = predicted_prices[-1] * (1 + predicted_return)
            predicted_prices.append(float(next_price))
            
            # Atualizar input para próxima previsão
            if day < days_forecast - 1:
                new_features = np.array([[predicted_return, rsi.values[-1], macd_hist.values[-1]]])
                new_features_norm = scaler_features.transform(new_features)
                current_input = np.concatenate([current_input[:, 1:, :], new_features_norm.reshape(1, 1, 3)], axis=1)
        
        prediction_time = (time.time() - prediction_start)
        metrics.record_prediction(prediction_time)
        
        # Preparar resposta
        return {
            "ticker": ticker,
            "company_name": company_name,
            "data_source": "Yahoo Finance (tempo real)",
            "last_update": datetime.now().isoformat(),
            "current_price": round(float(last_known_price), 2),
            "historical_data": {
                "days_used": len(prices),
                "min_price": round(float(min(prices)), 2),
                "max_price": round(float(max(prices)), 2),
                "avg_price": round(float(np.mean(prices)), 2),
                "last_prices": [round(p, 2) for p in prices[-10:]]
            },
            "predictions": {
                "days_forecast": days_forecast,
                "predicted_returns": [round(r * 100, 4) for r in predictions],
                "predicted_prices": [round(p, 2) for p in predicted_prices[1:]],
                "final_predicted_price": round(float(predicted_prices[-1]), 2),
                "total_return_percent": round((predicted_prices[-1] / last_known_price - 1) * 100, 2)
            },
            "indicators": {
                "last_rsi": round(float(rsi.values[-1]), 2),
                "last_macd_hist": round(float(macd_hist.values[-1]), 4),
                "trend": "alta" if predictions[-1] > 0 else "baixa"
            },
            "model_info": {
                "prediction_time_ms": round(prediction_time * 1000, 2),
                "model_type": "LSTM Bidirectional",
                "features_used": ["Return", "RSI_14", "MACD_Hist"]
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        # Registrar erro via record_request que já trata erros
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao processar previsão: {str(e)}"
        )


@app.get("/monitoring/dashboard", response_class=HTMLResponse, tags=["Monitoramento"])
def monitoring_dashboard():
    """Dashboard visual de monitoramento da API"""
    html_content = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🖥️ Monitoramento - API Previsão PETR4</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', system-ui, sans-serif;
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
            color: #f8fafc;
            min-height: 100vh;
            padding: 20px;
        }
        .header {
            text-align: center;
            margin-bottom: 30px;
            padding: 20px;
            background: rgba(30, 41, 59, 0.8);
            border-radius: 16px;
            border: 1px solid #334155;
        }
        .header h1 { font-size: 2rem; margin-bottom: 10px; }
        .header p { color: #94a3b8; }
        .status-badge {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 8px 16px;
            background: rgba(16, 185, 129, 0.2);
            border: 1px solid #10b981;
            border-radius: 999px;
            color: #10b981;
            font-weight: 500;
            margin-top: 15px;
        }
        .status-badge .dot {
            width: 10px;
            height: 10px;
            background: #10b981;
            border-radius: 50%;
            animation: pulse 2s infinite;
        }
        @keyframes pulse {
            0%, 100% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.7; transform: scale(1.1); }
        }
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .card {
            background: rgba(30, 41, 59, 0.9);
            border-radius: 16px;
            padding: 24px;
            border: 1px solid #334155;
            transition: transform 0.3s, box-shadow 0.3s;
        }
        .card:hover {
            transform: translateY(-4px);
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
        }
        .card-header {
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 16px;
        }
        .card-icon {
            font-size: 1.5rem;
        }
        .card-title {
            font-size: 0.85rem;
            color: #94a3b8;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        .card-value {
            font-size: 2.5rem;
            font-weight: 700;
            line-height: 1.2;
        }
        .card-subtitle {
            font-size: 0.875rem;
            color: #64748b;
            margin-top: 8px;
        }
        .card-value.green { color: #10b981; }
        .card-value.blue { color: #3b82f6; }
        .card-value.purple { color: #8b5cf6; }
        .card-value.orange { color: #f59e0b; }
        .card-value.red { color: #ef4444; }
        .chart-container {
            background: rgba(30, 41, 59, 0.9);
            border-radius: 16px;
            padding: 24px;
            border: 1px solid #334155;
            margin-bottom: 20px;
        }
        .chart-container h3 {
            margin-bottom: 20px;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .chart-wrapper {
            height: 250px;
            position: relative;
        }
        .endpoints-table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 10px;
        }
        .endpoints-table th,
        .endpoints-table td {
            padding: 12px 16px;
            text-align: left;
            border-bottom: 1px solid #334155;
        }
        .endpoints-table th {
            color: #94a3b8;
            font-weight: 500;
            font-size: 0.8rem;
            text-transform: uppercase;
        }
        .endpoints-table tr:hover {
            background: rgba(51, 65, 85, 0.5);
        }
        .method {
            display: inline-block;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 0.75rem;
            font-weight: 600;
        }
        .method.get { background: rgba(16, 185, 129, 0.2); color: #10b981; }
        .method.post { background: rgba(59, 130, 246, 0.2); color: #3b82f6; }
        .refresh-btn {
            position: fixed;
            bottom: 30px;
            right: 30px;
            padding: 16px 24px;
            background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%);
            border: none;
            border-radius: 12px;
            color: white;
            font-size: 1rem;
            font-weight: 500;
            cursor: pointer;
            display: flex;
            align-items: center;
            gap: 8px;
            box-shadow: 0 4px 20px rgba(99, 102, 241, 0.4);
            transition: transform 0.2s;
        }
        .refresh-btn:hover {
            transform: scale(1.05);
        }
        .auto-refresh {
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 0.875rem;
            color: #94a3b8;
        }
        .progress-bar {
            width: 100px;
            height: 4px;
            background: #334155;
            border-radius: 2px;
            overflow: hidden;
        }
        .progress-fill {
            height: 100%;
            background: #6366f1;
            animation: progress 10s linear infinite;
        }
        @keyframes progress {
            from { width: 100%; }
            to { width: 0%; }
        }
        footer {
            text-align: center;
            padding: 20px;
            color: #64748b;
            font-size: 0.875rem;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🖥️ Dashboard de Monitoramento</h1>
        <p>API de Previsão de Preços - PETR4 | Tech Challenge FIAP</p>
        <div class="status-badge">
            <span class="dot"></span>
            <span>Sistema Operacional</span>
        </div>
    </div>

    <div class="grid">
        <div class="card">
            <div class="card-header">
                <span class="card-icon">⏱️</span>
                <span class="card-title">Uptime</span>
            </div>
            <div class="card-value blue" id="uptime">--</div>
            <div class="card-subtitle">Tempo de atividade</div>
        </div>

        <div class="card">
            <div class="card-header">
                <span class="card-icon">📊</span>
                <span class="card-title">Total Requisições</span>
            </div>
            <div class="card-value green" id="totalRequests">--</div>
            <div class="card-subtitle" id="requestsPerMinute">-- req/min</div>
        </div>

        <div class="card">
            <div class="card-header">
                <span class="card-icon">🔮</span>
                <span class="card-title">Total Previsões</span>
            </div>
            <div class="card-value purple" id="totalPredictions">--</div>
            <div class="card-subtitle">Previsões realizadas</div>
        </div>

        <div class="card">
            <div class="card-header">
                <span class="card-icon">⚠️</span>
                <span class="card-title">Taxa de Erros</span>
            </div>
            <div class="card-value" id="errorRate">--</div>
            <div class="card-subtitle" id="totalErrors">-- erros</div>
        </div>

        <div class="card">
            <div class="card-header">
                <span class="card-icon">⚡</span>
                <span class="card-title">Tempo de Resposta</span>
            </div>
            <div class="card-value orange" id="avgResponseTime">--</div>
            <div class="card-subtitle">Média (últimas 100 req)</div>
        </div>

        <div class="card">
            <div class="card-header">
                <span class="card-icon">🧠</span>
                <span class="card-title">Tempo de Previsão</span>
            </div>
            <div class="card-value purple" id="avgPredictionTime">--</div>
            <div class="card-subtitle">Tempo do modelo</div>
        </div>

        <div class="card">
            <div class="card-header">
                <span class="card-icon">💻</span>
                <span class="card-title">CPU</span>
            </div>
            <div class="card-value blue" id="cpuUsage">--</div>
            <div class="card-subtitle">Uso atual</div>
        </div>

        <div class="card">
            <div class="card-header">
                <span class="card-icon">🧮</span>
                <span class="card-title">Memória</span>
            </div>
            <div class="card-value orange" id="memoryUsage">--</div>
            <div class="card-subtitle">Uso atual</div>
        </div>
    </div>

    <div class="chart-container">
        <h3>📈 Uso de Recursos</h3>
        <div class="chart-wrapper">
            <canvas id="resourceChart"></canvas>
        </div>
    </div>

    <div class="chart-container">
        <h3>⚡ Tempo de Resposta</h3>
        <div class="chart-wrapper">
            <canvas id="responseTimeChart"></canvas>
        </div>
    </div>

    <div class="chart-container">
        <h3>📊 Estatísticas por Endpoint</h3>
        <table class="endpoints-table">
            <thead>
                <tr>
                    <th>Endpoint</th>
                    <th>Requisições</th>
                    <th>Tempo Médio</th>
                    <th>Tempo Mín</th>
                    <th>Tempo Máx</th>
                    <th>Erros</th>
                </tr>
            </thead>
            <tbody id="endpointsTableBody">
            </tbody>
        </table>
    </div>

    <footer>
        <div class="auto-refresh">
            <span>🔄 Auto-refresh:</span>
            <div class="progress-bar">
                <div class="progress-fill"></div>
            </div>
            <span>10s</span>
        </div>
    </footer>

    <button class="refresh-btn" onclick="loadData()">
        🔄 Atualizar Agora
    </button>

    <script>
        let resourceChart, responseTimeChart;

        async function loadData() {
            try {
                // Carregar métricas
                const metricsRes = await fetch('/monitoring/metrics');
                const metrics = await metricsRes.json();

                document.getElementById('uptime').textContent = metrics.uptime_formatted;
                document.getElementById('totalRequests').textContent = metrics.total_requests.toLocaleString();
                document.getElementById('requestsPerMinute').textContent = metrics.requests_per_minute.toFixed(1) + ' req/min';
                document.getElementById('totalPredictions').textContent = metrics.total_predictions.toLocaleString();
                document.getElementById('totalErrors').textContent = metrics.total_errors + ' erros';
                
                const errorRateEl = document.getElementById('errorRate');
                errorRateEl.textContent = metrics.error_rate_percent.toFixed(2) + '%';
                errorRateEl.className = 'card-value ' + (metrics.error_rate_percent < 1 ? 'green' : metrics.error_rate_percent < 5 ? 'orange' : 'red');
                
                document.getElementById('avgResponseTime').textContent = metrics.avg_response_time_ms.toFixed(1) + ' ms';
                document.getElementById('avgPredictionTime').textContent = metrics.avg_prediction_time_ms.toFixed(1) + ' ms';
                document.getElementById('cpuUsage').textContent = metrics.current_cpu_percent.toFixed(1) + '%';
                document.getElementById('memoryUsage').textContent = metrics.current_memory_mb.toFixed(1) + ' MB';

                // Carregar recursos
                const resourcesRes = await fetch('/monitoring/resources');
                const resources = await resourcesRes.json();
                updateResourceChart(resources);

                // Carregar histórico de respostas
                const historyRes = await fetch('/monitoring/history?limit=50');
                const history = await historyRes.json();
                updateResponseTimeChart(history);

                // Carregar endpoints
                const endpointsRes = await fetch('/monitoring/endpoints');
                const endpoints = await endpointsRes.json();
                updateEndpointsTable(endpoints);

            } catch (error) {
                console.error('Erro ao carregar dados:', error);
            }
        }

        function updateResourceChart(data) {
            const ctx = document.getElementById('resourceChart').getContext('2d');
            
            const cpuData = data.cpu.slice(-30);
            const memoryData = data.memory.slice(-30);
            
            const labels = cpuData.map((_, i) => i + 1);

            if (resourceChart) {
                resourceChart.data.labels = labels;
                resourceChart.data.datasets[0].data = cpuData.map(d => d.value);
                resourceChart.data.datasets[1].data = memoryData.map(d => d.value);
                resourceChart.update();
            } else {
                resourceChart = new Chart(ctx, {
                    type: 'line',
                    data: {
                        labels: labels,
                        datasets: [{
                            label: 'CPU (%)',
                            data: cpuData.map(d => d.value),
                            borderColor: '#3b82f6',
                            backgroundColor: 'rgba(59, 130, 246, 0.1)',
                            fill: true,
                            tension: 0.4
                        }, {
                            label: 'Memória (MB)',
                            data: memoryData.map(d => d.value),
                            borderColor: '#f59e0b',
                            backgroundColor: 'rgba(245, 158, 11, 0.1)',
                            fill: true,
                            tension: 0.4,
                            yAxisID: 'y1'
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: { legend: { labels: { color: '#94a3b8' } } },
                        scales: {
                            x: { grid: { color: '#334155' }, ticks: { color: '#64748b' } },
                            y: { 
                                grid: { color: '#334155' }, 
                                ticks: { color: '#64748b' },
                                title: { display: true, text: 'CPU %', color: '#94a3b8' }
                            },
                            y1: {
                                position: 'right',
                                grid: { display: false },
                                ticks: { color: '#64748b' },
                                title: { display: true, text: 'Memória MB', color: '#94a3b8' }
                            }
                        }
                    }
                });
            }
        }

        function updateResponseTimeChart(history) {
            const ctx = document.getElementById('responseTimeChart').getContext('2d');
            
            const labels = history.map((_, i) => i + 1);
            const data = history.map(h => h.response_time_ms);

            if (responseTimeChart) {
                responseTimeChart.data.labels = labels;
                responseTimeChart.data.datasets[0].data = data;
                responseTimeChart.update();
            } else {
                responseTimeChart = new Chart(ctx, {
                    type: 'line',
                    data: {
                        labels: labels,
                        datasets: [{
                            label: 'Tempo de Resposta (ms)',
                            data: data,
                            borderColor: '#10b981',
                            backgroundColor: 'rgba(16, 185, 129, 0.1)',
                            fill: true,
                            tension: 0.4,
                            pointRadius: 2
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: { legend: { labels: { color: '#94a3b8' } } },
                        scales: {
                            x: { grid: { color: '#334155' }, ticks: { color: '#64748b' } },
                            y: { grid: { color: '#334155' }, ticks: { color: '#64748b' } }
                        }
                    }
                });
            }
        }

        function updateEndpointsTable(endpoints) {
            const tbody = document.getElementById('endpointsTableBody');
            tbody.innerHTML = '';
            
            for (const [endpoint, stats] of Object.entries(endpoints)) {
                const method = endpoint.includes('predict') || endpoint.includes('indicators') ? 'POST' : 'GET';
                const row = document.createElement('tr');
                row.innerHTML = `
                    <td><span class="method ${method.toLowerCase()}">${method}</span> ${endpoint}</td>
                    <td>${stats.total_requests.toLocaleString()}</td>
                    <td>${stats.avg_response_time_ms.toFixed(2)} ms</td>
                    <td>${stats.min_response_time_ms.toFixed(2)} ms</td>
                    <td>${stats.max_response_time_ms.toFixed(2)} ms</td>
                    <td style="color: ${stats.error_count > 0 ? '#ef4444' : '#10b981'}">${stats.error_count}</td>
                `;
                tbody.appendChild(row);
            }
        }

        // Carregar dados iniciais
        loadData();

        // Auto-refresh a cada 10 segundos
        setInterval(loadData, 10000);
    </script>
</body>
</html>
    """
    return HTMLResponse(content=html_content)


@app.post("/predict", response_model=PredictionResponse, tags=["Previsão"])
def predict_next_day(data: StockPricesInput):
    """
    Prevê o preço do próximo dia baseado em dados históricos.
    
    **Requisitos:**
    - Mínimo de 80 preços de fechamento históricos
    - Preços devem estar em ordem cronológica (mais antigo primeiro)
    
    **Retorno:**
    - Último preço real
    - Variação percentual prevista
    - Preço previsto para o próximo dia
    """
    try:
        df = pd.DataFrame(data.prices, columns=['Close'])

        if len(df) < 80:
            raise HTTPException(
                status_code=400, 
                detail="Envie pelo menos 80 dias de preços históricos para cálculo dos indicadores."
            )

        df = calculate_indicators(df)
        df_limpo = df.dropna()

        if len(df_limpo) < 60:
            raise HTTPException(
                status_code=400, 
                detail="Dados insuficientes após cálculo de indicadores. Verifique se há valores válidos."
            )

        # Preparar dados para previsão (últimos 60 dias)
        df_window = df_limpo.tail(60)
        features = df_window[['Return', 'RSI_14', 'MACD_Hist']].values
        features_scaled = scaler_features.transform(features)
        input_data = np.reshape(features_scaled, (1, 60, 3))

        # Fazer previsão (com medição de tempo)
        pred_start = time.time()
        predicted_return_scaled = model.predict(input_data, verbose=0)
        pred_time = time.time() - pred_start
        metrics.record_prediction(pred_time)
        
        predicted_return = scaler_target.inverse_transform(predicted_return_scaled)[0][0]

        last_real_price = float(df['Close'].iloc[-1])
        predicted_price = last_real_price * (1 + predicted_return)

        return {
            "ticker": data.ticker or "PETR4",
            "ultimo_preco_real": round(last_real_price, 2),
            "variacao_prevista_pct": f"{predicted_return * 100:.2f}%",
            "preco_previsto_amanha": round(predicted_price, 2),
            "timestamp": datetime.now().isoformat(),
            "confianca": get_confidence_level(predicted_return)
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro interno: {str(e)}")


@app.post("/predict/multiple", response_model=MultiplePredictionResponse, tags=["Previsão"])
def predict_multiple_days(
    data: StockPricesInput,
    days: int = Query(default=5, ge=1, le=30, description="Número de dias para prever (1-30)")
):
    """
    Prevê os preços dos próximos N dias (previsão iterativa).
    
    **Atenção:** Previsões mais distantes têm maior incerteza, 
    pois são baseadas em previsões anteriores.
    
    **Parâmetros:**
    - `days`: Número de dias para prever (padrão: 5, máximo: 30)
    """
    try:
        df = pd.DataFrame(data.prices, columns=['Close'])

        if len(df) < 80:
            raise HTTPException(
                status_code=400, 
                detail="Envie pelo menos 80 dias de preços históricos."
            )

        previsoes = []
        current_prices = data.prices.copy()

        for dia in range(1, days + 1):
            # Recalcular indicadores com os preços atualizados
            df_temp = pd.DataFrame(current_prices, columns=['Close'])
            df_temp = calculate_indicators(df_temp)
            df_limpo = df_temp.dropna()

            if len(df_limpo) < 60:
                break

            df_window = df_limpo.tail(60)
            features = df_window[['Return', 'RSI_14', 'MACD_Hist']].values
            features_scaled = scaler_features.transform(features)
            input_data = np.reshape(features_scaled, (1, 60, 3))

            pred_start = time.time()
            predicted_return_scaled = model.predict(input_data, verbose=0)
            pred_time = time.time() - pred_start
            metrics.record_prediction(pred_time)
            
            predicted_return = scaler_target.inverse_transform(predicted_return_scaled)[0][0]

            last_price = current_prices[-1]
            predicted_price = last_price * (1 + predicted_return)

            previsoes.append({
                "dia": dia,
                "preco_previsto": round(predicted_price, 2),
                "variacao_pct": f"{predicted_return * 100:.2f}%"
            })

            # Adicionar preço previsto para próxima iteração
            current_prices.append(predicted_price)

        ultimo_preco_real = float(data.prices[-1])
        preco_final = previsoes[-1]["preco_previsto"] if previsoes else ultimo_preco_real
        variacao_total = ((preco_final / ultimo_preco_real) - 1) * 100

        return {
            "ticker": data.ticker or "PETR4",
            "previsoes": previsoes,
            "ultimo_preco_real": round(ultimo_preco_real, 2),
            "preco_final_previsto": round(preco_final, 2),
            "variacao_total_pct": f"{variacao_total:.2f}%",
            "timestamp": datetime.now().isoformat()
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro interno: {str(e)}")


@app.post("/indicators", response_model=IndicatorsResponse, tags=["Análise"])
def get_indicators(data: StockPricesInput):
    """
    Calcula e retorna os indicadores técnicos dos dados fornecidos.
    
    **Indicadores calculados:**
    - RSI (14 períodos)
    - MACD Histogram
    - Retorno do último dia
    - Média de retornos dos últimos 5 dias
    """
    try:
        df = pd.DataFrame(data.prices, columns=['Close'])

        if len(df) < 30:
            raise HTTPException(
                status_code=400, 
                detail="Envie pelo menos 30 dias de preços para cálculo dos indicadores."
            )

        df = calculate_indicators(df)
        df_limpo = df.dropna()

        if len(df_limpo) < 5:
            raise HTTPException(
                status_code=400, 
                detail="Dados insuficientes após cálculo de indicadores."
            )

        ultimo = df_limpo.iloc[-1]
        media_retornos = df_limpo['Return'].tail(5).mean()

        return {
            "ticker": data.ticker or "PETR4",
            "ultimo_preco": round(float(df['Close'].iloc[-1]), 2),
            "rsi_14": round(float(ultimo['RSI_14']), 2),
            "macd_histogram": round(float(ultimo['MACD_Hist']), 4),
            "retorno_ultimo_dia": round(float(ultimo['Return']) * 100, 2),
            "media_retornos_5d": round(float(media_retornos) * 100, 2),
            "timestamp": datetime.now().isoformat()
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro interno: {str(e)}")


if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
