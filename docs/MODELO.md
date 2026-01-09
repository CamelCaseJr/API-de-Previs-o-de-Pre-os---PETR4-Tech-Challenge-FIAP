# 🧠 Documentação do Modelo de Machine Learning

## Visão Geral

O modelo de previsão de preços utiliza uma arquitetura de **Rede Neural Recorrente LSTM Bidirecional** (Long Short-Term Memory) para prever retornos futuros de ações baseado em dados históricos e indicadores técnicos.

## Por que LSTM?

### Vantagens para Séries Temporais Financeiras

1. **Memória de Longo Prazo**: LSTMs podem capturar dependências de longo prazo nos dados
2. **Tratamento de Sequências**: Ideal para dados sequenciais como preços de ações
3. **Robustez ao Ruído**: Mecanismos de gates filtram informações irrelevantes
4. **Bidirecionalidade**: Captura padrões tanto do passado quanto do contexto futuro

### Por que Bidirecional?

O modelo bidirecional processa a sequência em duas direções:
- **Forward**: Do passado para o futuro
- **Backward**: Do futuro para o passado

Isso permite capturar padrões que dependem de contexto em ambas as direções.

---

## Arquitetura do Modelo

```
┌─────────────────────────────────────────────────────────────┐
│                      INPUT LAYER                             │
│                   Shape: (60, 3)                             │
│                                                              │
│   60 timesteps × 3 features:                                │
│   • Return (retorno diário)                                  │
│   • RSI_14 (Índice de Força Relativa)                       │
│   • MACD_Histogram                                           │
└─────────────────────────────┬───────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              BIDIRECTIONAL LSTM LAYER 1                      │
│                                                              │
│   • Units: 128 (256 com bidirecional)                       │
│   • return_sequences: True                                   │
│   • Regularização: L2                                        │
│                                                              │
│   ┌─────────────┐         ┌─────────────┐                   │
│   │   Forward   │ ─────── │  Backward   │                   │
│   │   LSTM 128  │         │  LSTM 128   │                   │
│   └─────────────┘         └─────────────┘                   │
└─────────────────────────────┬───────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    DROPOUT LAYER                             │
│                      Rate: 0.2                               │
│            (Previne overfitting)                             │
└─────────────────────────────┬───────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              BIDIRECTIONAL LSTM LAYER 2                      │
│                                                              │
│   • Units: 64 (128 com bidirecional)                        │
│   • return_sequences: False                                  │
│   • Regularização: L2                                        │
│                                                              │
│   ┌─────────────┐         ┌─────────────┐                   │
│   │   Forward   │ ─────── │  Backward   │                   │
│   │   LSTM 64   │         │  LSTM 64    │                   │
│   └─────────────┘         └─────────────┘                   │
└─────────────────────────────┬───────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    DROPOUT LAYER                             │
│                      Rate: 0.2                               │
└─────────────────────────────┬───────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    DENSE LAYER                               │
│                                                              │
│   • Units: 32                                                │
│   • Activation: ReLU                                         │
│   • Regularização: L2                                        │
└─────────────────────────────┬───────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   OUTPUT LAYER                               │
│                                                              │
│   • Units: 1                                                 │
│   • Activation: Linear                                       │
│   • Output: Retorno previsto (normalizado)                   │
└─────────────────────────────────────────────────────────────┘
```

### Parâmetros do Modelo

| Camada | Parâmetros |
|--------|------------|
| Bidirectional LSTM 1 | ~330,000 |
| Dropout 1 | 0 |
| Bidirectional LSTM 2 | ~99,000 |
| Dropout 2 | 0 |
| Dense | ~4,100 |
| Output | ~33 |
| **Total** | **~433,000** |

---

## Features de Entrada

### 1. Return (Retorno Diário)

O retorno logarítmico diário captura a variação percentual do preço:

$$
Return_t = \frac{P_t - P_{t-1}}{P_{t-1}}
$$

**Importância**: Captura o momentum e direção do movimento de preços.

### 2. RSI (Relative Strength Index)

Indicador de momentum que mede velocidade e mudança de movimentos de preço:

$$
RSI = 100 - \frac{100}{1 + RS}
$$

Onde:
$$
RS = \frac{\text{Média de ganhos (14 dias)}}{\text{Média de perdas (14 dias)}}
$$

**Interpretação**:
- RSI > 70: Sobrecomprado (possível correção para baixo)
- RSI < 30: Sobrevendido (possível correção para cima)
- RSI ≈ 50: Neutro

### 3. MACD Histogram

Diferença entre a linha MACD e a linha de sinal:

$$
MACD_{line} = EMA_{12} - EMA_{26}
$$
$$
Signal_{line} = EMA_9(MACD_{line})
$$
$$
MACD_{hist} = MACD_{line} - Signal_{line}
$$

**Interpretação**:
- Histograma positivo e crescente: Momentum de alta
- Histograma negativo e decrescente: Momentum de baixa
- Cruzamento do zero: Possível mudança de tendência

---

## Pré-processamento

### Normalização

Os dados são normalizados usando MinMaxScaler com range (-1, 1):

$$
X_{norm} = \frac{2(X - X_{min})}{X_{max} - X_{min}} - 1
$$

**Motivos**:
- LSTMs funcionam melhor com valores normalizados
- Previne que features com maior magnitude dominem
- Melhora a convergência do treinamento

### Janela Temporal

O modelo usa uma janela deslizante de **60 dias**:

```
Entrada: [dia_1, dia_2, ..., dia_60]
Saída: retorno_dia_61
```

**Por que 60 dias?**
- Aproximadamente 3 meses de trading
- Captura tendências de médio prazo
- Balanceia entre contexto suficiente e noise

---

## Treinamento

### Dataset

- **Ativo**: PETR4.SA (Petrobras)
- **Período**: 2010-2024
- **Total de amostras**: ~3,500 dias úteis
- **Split**: 80% treino / 20% validação

### Hiperparâmetros

| Parâmetro | Valor |
|-----------|-------|
| Optimizer | Adam |
| Learning Rate | 0.001 |
| Loss Function | MSE (Mean Squared Error) |
| Batch Size | 32 |
| Epochs | 100 (com Early Stopping) |
| Early Stopping Patience | 10 |

### Regularização

- **Dropout**: 20% entre camadas LSTM
- **L2 Regularization**: 0.001 nas camadas densas
- **Early Stopping**: Monitora val_loss

### Métricas de Avaliação

| Métrica | Valor (Validação) |
|---------|-------------------|
| MSE | ~0.0001 |
| MAE | ~0.008 |
| RMSE | ~0.01 |
| R² | ~0.15 |

**Nota**: R² relativamente baixo é esperado para previsão de retornos financeiros, dado a natureza estocástica do mercado.

---

## Previsão

### Processo de Inferência

1. **Receber dados**: Mínimo 80 preços de fechamento
2. **Calcular features**: Return, RSI, MACD para cada dia
3. **Normalizar**: Aplicar scalers treinados
4. **Criar sequência**: Últimos 60 dias
5. **Prever**: Modelo retorna retorno normalizado
6. **Desnormalizar**: Converter para retorno real
7. **Calcular preço**: `preço_previsto = preço_atual × (1 + retorno)`

### Previsão Multi-step

Para prever múltiplos dias, usamos abordagem recursiva:

```python
for dia in range(dias_previsao):
    # Prever próximo retorno
    retorno = modelo.predict(sequencia)
    
    # Calcular novo preço
    novo_preco = preco_atual * (1 + retorno)
    
    # Atualizar sequência com nova previsão
    sequencia = atualizar_sequencia(sequencia, retorno)
```

**Limitação**: Erros se acumulam em previsões de longo prazo.

---

## Limitações e Considerações

### Limitações do Modelo

1. **Não captura eventos externos**: Notícias, políticas, eventos globais
2. **Baseado em dados históricos**: Assume que padrões passados se repetem
3. **Acumulação de erros**: Previsões longas têm maior incerteza
4. **Específico para PETR4**: Treinado apenas com dados da Petrobras

### Quando o Modelo Pode Falhar

- **Eventos de cisne negro**: Crises, pandemias, guerras
- **Mudanças estruturais**: Nova regulação, mudança de gestão
- **Alta volatilidade**: Períodos de extrema incerteza
- **Dados fora da distribuição**: Preços muito diferentes do histórico

### Recomendações de Uso

1. ✅ Use como **uma ferramenta** de análise, não como única fonte
2. ✅ Combine com **análise fundamentalista**
3. ✅ Considere o **contexto macroeconômico**
4. ✅ Defina **stop-loss** e **gestão de risco**
5. ❌ **Não** use para decisões automáticas de trading
6. ❌ **Não** invista mais do que pode perder

---

## Arquivos do Modelo

```
models/
├── modelo_petrobras_retornos.h5      # Pesos do modelo Keras
├── scaler_features_retornos.pkl      # Scaler das features (X)
└── scaler_target_retornos.pkl        # Scaler do target (y)
```

### Carregamento

```python
from tensorflow.keras.models import load_model
import joblib

# Carregar modelo
model = load_model('models/modelo_petrobras_retornos.h5')

# Carregar scalers
scaler_features = joblib.load('models/scaler_features_retornos.pkl')
scaler_target = joblib.load('models/scaler_target_retornos.pkl')
```

---

## Melhorias Futuras

1. **Ensemble de modelos**: Combinar múltiplos modelos
2. **Attention mechanism**: Transformer-based architecture
3. **Mais features**: Volume, order book, sentiment
4. **Multi-asset**: Treinar com múltiplas ações
5. **Retraining automático**: Atualização periódica do modelo
6. **Uncertainty quantification**: Intervalos de confiança

---

## Referências

1. Hochreiter, S., & Schmidhuber, J. (1997). Long Short-Term Memory
2. Graves, A., & Schmidhuber, J. (2005). Framewise phoneme classification with bidirectional LSTM
3. Fischer, T., & Krauss, C. (2018). Deep learning with long short-term memory networks for financial market predictions
