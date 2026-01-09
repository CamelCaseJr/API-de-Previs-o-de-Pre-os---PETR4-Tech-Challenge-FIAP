"""
Script de teste para a API RESTful de Previsão de Preços
Testa todos os endpoints disponíveis
"""

import requests
import yfinance as yf
import pandas as pd
import json

BASE_URL = "http://127.0.0.1:8000"


def get_real_prices(days=100):
    """Baixa dados reais da Petrobras via yfinance"""
    print("📊 Baixando dados reais da Petrobras...")
    df = yf.download("PETR4.SA", period="6mo", progress=False)
    
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    
    precos = df['Close'].tail(days).values.tolist()
    print(f"   ✓ {len(precos)} dias de dados obtidos")
    return precos


def test_health():
    """Testa endpoint de health check"""
    print("\n" + "="*50)
    print("🏥 TESTE: Health Check (GET /health)")
    print("="*50)
    
    response = requests.get(f"{BASE_URL}/health")
    
    if response.status_code == 200:
        print("✅ API está saudável!")
        print(json.dumps(response.json(), indent=2))
    else:
        print(f"❌ Erro: {response.status_code}")
        print(response.text)


def test_model_info():
    """Testa endpoint de informações do modelo"""
    print("\n" + "="*50)
    print("🤖 TESTE: Informações do Modelo (GET /model/info)")
    print("="*50)
    
    response = requests.get(f"{BASE_URL}/model/info")
    
    if response.status_code == 200:
        print("✅ Informações do modelo:")
        data = response.json()
        print(f"   Nome: {data['nome']}")
        print(f"   Arquitetura: {data['arquitetura']}")
        print(f"   Features: {', '.join(data['features'])}")
        print(f"   Janela temporal: {data['janela_temporal']} dias")
    else:
        print(f"❌ Erro: {response.status_code}")


def test_predict(precos):
    """Testa endpoint de previsão simples"""
    print("\n" + "="*50)
    print("🔮 TESTE: Previsão Simples (POST /predict)")
    print("="*50)
    
    payload = {"prices": precos, "ticker": "PETR4"}
    response = requests.post(f"{BASE_URL}/predict", json=payload)
    
    if response.status_code == 200:
        data = response.json()
        print("✅ Previsão realizada com sucesso!")
        print(f"   Ticker: {data['ticker']}")
        print(f"   Último preço real: R$ {data['ultimo_preco_real']}")
        print(f"   Variação prevista: {data['variacao_prevista_pct']}")
        print(f"   Preço previsto amanhã: R$ {data['preco_previsto_amanha']}")
        print(f"   Confiança: {data['confianca']}")
    else:
        print(f"❌ Erro: {response.status_code}")
        print(response.text)


def test_predict_multiple(precos, days=5):
    """Testa endpoint de previsão múltipla"""
    print("\n" + "="*50)
    print(f"📈 TESTE: Previsão Múltipla - {days} dias (POST /predict/multiple)")
    print("="*50)
    
    payload = {"prices": precos, "ticker": "PETR4"}
    response = requests.post(f"{BASE_URL}/predict/multiple?days={days}", json=payload)
    
    if response.status_code == 200:
        data = response.json()
        print("✅ Previsões para os próximos dias:")
        print(f"   Último preço real: R$ {data['ultimo_preco_real']}")
        print("\n   Previsões:")
        for prev in data['previsoes']:
            print(f"      Dia {prev['dia']}: R$ {prev['preco_previsto']} ({prev['variacao_pct']})")
        print(f"\n   Preço final previsto: R$ {data['preco_final_previsto']}")
        print(f"   Variação total: {data['variacao_total_pct']}")
    else:
        print(f"❌ Erro: {response.status_code}")
        print(response.text)


def test_indicators(precos):
    """Testa endpoint de indicadores técnicos"""
    print("\n" + "="*50)
    print("📉 TESTE: Indicadores Técnicos (POST /indicators)")
    print("="*50)
    
    payload = {"prices": precos, "ticker": "PETR4"}
    response = requests.post(f"{BASE_URL}/indicators", json=payload)
    
    if response.status_code == 200:
        data = response.json()
        print("✅ Indicadores calculados:")
        print(f"   Último preço: R$ {data['ultimo_preco']}")
        print(f"   RSI (14): {data['rsi_14']}")
        print(f"   MACD Histogram: {data['macd_histogram']}")
        print(f"   Retorno último dia: {data['retorno_ultimo_dia']}%")
        print(f"   Média retornos (5d): {data['media_retornos_5d']}%")
    else:
        print(f"❌ Erro: {response.status_code}")
        print(response.text)


def test_error_handling():
    """Testa tratamento de erros"""
    print("\n" + "="*50)
    print("⚠️  TESTE: Tratamento de Erros")
    print("="*50)
    
    # Teste com dados insuficientes
    payload = {"prices": [35.0] * 50}  # Apenas 50 dias (mínimo é 80)
    response = requests.post(f"{BASE_URL}/predict", json=payload)
    
    if response.status_code == 422:
        print("✅ Erro 422 tratado corretamente (validação Pydantic)")
        print(f"   Mensagem: dados insuficientes detectados")
    elif response.status_code == 400:
        print("✅ Erro 400 tratado corretamente (dados insuficientes)")
        print(f"   Mensagem: {response.json()['detail']}")
    else:
        print(f"⚠️  Status code inesperado: {response.status_code}")


def main():
    """Executa todos os testes"""
    print("\n" + "🚀 " + "="*46 + " 🚀")
    print("   TESTES DA API DE PREVISÃO DE PREÇOS - PETR4")
    print("🚀 " + "="*46 + " 🚀")
    
    # 1. Verificar se API está online
    try:
        requests.get(f"{BASE_URL}/health", timeout=5)
    except requests.exceptions.ConnectionError:
        print("\n❌ ERRO: API não está rodando!")
        print("   Execute primeiro: python src/app.py")
        return
    
    # 2. Baixar dados reais
    precos = get_real_prices(100)
    
    # 3. Executar testes
    test_health()
    test_model_info()
    test_predict(precos)
    test_predict_multiple(precos, days=5)
    test_indicators(precos)
    test_error_handling()
    
    print("\n" + "="*50)
    print("✅ TODOS OS TESTES CONCLUÍDOS!")
    print("="*50)
    print("\n📚 Documentação interativa disponível em:")
    print(f"   Swagger UI: {BASE_URL}/docs")
    print(f"   ReDoc: {BASE_URL}/redoc")


if __name__ == "__main__":
    main()
