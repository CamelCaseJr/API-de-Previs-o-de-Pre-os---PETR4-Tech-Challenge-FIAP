/**
 * Dashboard de Previsão de Preços - PETR4
 * JavaScript para interação com a API FastAPI
 * Com busca automática de dados em tempo real
 */

// ========================================
// Configuração
// ========================================
const API_BASE_URL = 'http://127.0.0.1:8000';

// Dados de exemplo para demonstração
const SAMPLE_PRICES = [
    36.50, 36.80, 36.45, 37.10, 36.90, 37.20, 37.50, 37.30, 37.80, 38.10,
    37.90, 38.20, 38.50, 38.30, 38.70, 38.40, 38.90, 39.10, 38.80, 39.30,
    39.50, 39.20, 39.70, 39.40, 39.90, 40.10, 39.80, 40.30, 40.50, 40.20,
    40.70, 40.40, 40.90, 41.10, 40.80, 41.30, 41.50, 41.20, 41.70, 41.40,
    41.90, 42.10, 41.80, 42.30, 42.00, 41.70, 41.40, 41.10, 40.80, 40.50,
    40.20, 39.90, 39.60, 39.30, 39.00, 38.70, 38.40, 38.10, 37.80, 37.50,
    37.20, 36.90, 36.60, 36.30, 36.00, 35.70, 35.40, 35.10, 34.80, 34.50,
    34.20, 33.90, 33.60, 33.30, 33.00, 32.70, 32.40, 32.10, 31.80, 31.50,
    31.20, 30.90, 30.60, 30.30, 30.00, 29.70, 30.00, 30.30, 30.60, 30.90,
    31.20, 31.50, 31.80, 32.10, 32.40, 32.70, 33.00, 33.30, 33.60, 33.90
];

// Tickers populares brasileiros
const POPULAR_TICKERS = [
    { code: 'PETR4.SA', name: 'Petrobras PN' },
    { code: 'VALE3.SA', name: 'Vale ON' },
    { code: 'ITUB4.SA', name: 'Itaú Unibanco PN' },
    { code: 'BBDC4.SA', name: 'Bradesco PN' },
    { code: 'ABEV3.SA', name: 'Ambev ON' },
    { code: 'B3SA3.SA', name: 'B3 ON' },
    { code: 'WEGE3.SA', name: 'WEG ON' },
    { code: 'MGLU3.SA', name: 'Magazine Luiza ON' }
];

// ========================================
// Estado da Aplicação
// ========================================
let predictionChart = null;
let customPredictionChart = null;
let currentPredictionDays = 5;
let realTimeData = null; // Armazenar dados em tempo real
let dashboardData = {
    lastPrice: null,
    predictedPrice: null,
    variation: null,
    rsi: null,
    macd: null,
    confidence: null,
    predictions: []
};

// ========================================
// Inicialização
// ========================================
document.addEventListener('DOMContentLoaded', () => {
    initNavigation();
    initDatetime();
    initCharts();
    initEventListeners();
    checkApiStatus();
    loadDashboardData();
});

// ========================================
// Navegação
// ========================================
function initNavigation() {
    const navItems = document.querySelectorAll('.nav-item');
    const menuToggle = document.getElementById('menuToggle');
    const sidebar = document.querySelector('.sidebar');
    
    navItems.forEach(item => {
        item.addEventListener('click', () => {
            const section = item.dataset.section;
            
            // Update active nav
            navItems.forEach(nav => nav.classList.remove('active'));
            item.classList.add('active');
            
            // Show section
            document.querySelectorAll('.section').forEach(sec => sec.classList.remove('active'));
            document.getElementById(section).classList.add('active');
            
            // Update title
            document.getElementById('pageTitle').textContent = 
                item.querySelector('span:last-child').textContent;
            
            // Close mobile menu
            sidebar.classList.remove('open');
            
            // Load section-specific data
            if (section === 'about') {
                loadModelInfo();
            }
        });
    });
    
    menuToggle.addEventListener('click', () => {
        sidebar.classList.toggle('open');
    });
}

// ========================================
// Data e Hora
// ========================================
function initDatetime() {
    function updateDatetime() {
        const now = new Date();
        const options = { 
            weekday: 'short', 
            day: '2-digit', 
            month: 'short',
            hour: '2-digit',
            minute: '2-digit'
        };
        document.getElementById('datetime').textContent = 
            now.toLocaleDateString('pt-BR', options);
    }
    
    updateDatetime();
    setInterval(updateDatetime, 60000);
}

// ========================================
// Charts
// ========================================
function initCharts() {
    const ctx = document.getElementById('predictionChart');
    if (!ctx) return;
    
    predictionChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: 'Preço Previsto',
                data: [],
                borderColor: '#6366f1',
                backgroundColor: 'rgba(99, 102, 241, 0.1)',
                fill: true,
                tension: 0.4,
                pointBackgroundColor: '#6366f1',
                pointBorderColor: '#fff',
                pointBorderWidth: 2,
                pointRadius: 6,
                pointHoverRadius: 8
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    backgroundColor: '#1e293b',
                    titleColor: '#f8fafc',
                    bodyColor: '#94a3b8',
                    borderColor: '#334155',
                    borderWidth: 1,
                    padding: 12,
                    displayColors: false,
                    callbacks: {
                        label: function(context) {
                            return `R$ ${context.parsed.y.toFixed(2)}`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: {
                        color: 'rgba(51, 65, 85, 0.5)',
                        drawBorder: false
                    },
                    ticks: {
                        color: '#64748b'
                    }
                },
                y: {
                    grid: {
                        color: 'rgba(51, 65, 85, 0.5)',
                        drawBorder: false
                    },
                    ticks: {
                        color: '#64748b',
                        callback: function(value) {
                            return 'R$ ' + value.toFixed(2);
                        }
                    }
                }
            },
            interaction: {
                intersect: false,
                mode: 'index'
            }
        }
    });
}

function updatePredictionChart(predictions, lastPrice) {
    if (!predictionChart) return;
    
    const labels = ['Hoje', ...predictions.map(p => `Dia ${p.dia}`)];
    const data = [lastPrice, ...predictions.map(p => p.preco_previsto)];
    
    predictionChart.data.labels = labels;
    predictionChart.data.datasets[0].data = data;
    predictionChart.update();
}

function createCustomChart(predictions, lastPrice) {
    const ctx = document.getElementById('customPredictionChart');
    if (!ctx) return;
    
    if (customPredictionChart) {
        customPredictionChart.destroy();
    }
    
    const labels = ['Atual', ...predictions.map(p => `Dia ${p.dia}`)];
    const data = [lastPrice, ...predictions.map(p => p.preco_previsto)];
    
    customPredictionChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Preço',
                data: data,
                borderColor: '#10b981',
                backgroundColor: 'rgba(16, 185, 129, 0.1)',
                fill: true,
                tension: 0.4,
                pointBackgroundColor: '#10b981',
                pointBorderColor: '#fff',
                pointBorderWidth: 2,
                pointRadius: 5
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: '#1e293b',
                    callbacks: {
                        label: ctx => `R$ ${ctx.parsed.y.toFixed(2)}`
                    }
                }
            },
            scales: {
                x: {
                    grid: { color: 'rgba(51, 65, 85, 0.5)' },
                    ticks: { color: '#64748b' }
                },
                y: {
                    grid: { color: 'rgba(51, 65, 85, 0.5)' },
                    ticks: {
                        color: '#64748b',
                        callback: v => 'R$ ' + v.toFixed(2)
                    }
                }
            }
        }
    });
}

// ========================================
// Event Listeners
// ========================================
function initEventListeners() {
    // Days buttons
    document.querySelectorAll('.btn-days').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.btn-days').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            currentPredictionDays = parseInt(btn.dataset.days);
            loadDashboardPredictions();
        });
    });
    
    // Price input counter
    const pricesInput = document.getElementById('pricesInput');
    if (pricesInput) {
        pricesInput.addEventListener('input', () => {
            const prices = parsePrices(pricesInput.value);
            document.getElementById('priceCount').textContent = prices.length;
        });
    }
    
    // Load sample button
    const loadSampleBtn = document.getElementById('loadSampleBtn');
    if (loadSampleBtn) {
        loadSampleBtn.addEventListener('click', () => {
            document.getElementById('pricesInput').value = SAMPLE_PRICES.join('\n');
            document.getElementById('priceCount').textContent = SAMPLE_PRICES.length;
            showToast('Dados de exemplo carregados!', 'success');
        });
    }
    
    // Fetch real data button
    const fetchRealDataBtn = document.getElementById('fetchRealDataBtn');
    if (fetchRealDataBtn) {
        fetchRealDataBtn.addEventListener('click', fetchRealTimeData);
    }
    
    // Auto predict button
    const autoPredictBtn = document.getElementById('autoPredictBtn');
    if (autoPredictBtn) {
        autoPredictBtn.addEventListener('click', handleAutoPrediction);
    }
    
    // Predict button
    const predictBtn = document.getElementById('predictBtn');
    if (predictBtn) {
        predictBtn.addEventListener('click', handleCustomPrediction);
    }
}

// ========================================
// Real-time Data Functions
// ========================================
async function fetchRealTimeData() {
    const tickerInput = document.getElementById('tickerInput');
    const ticker = tickerInput?.value || 'PETR4';
    
    showLoading(true);
    updateFetchStatus('loading', `Buscando dados de ${ticker}...`);
    
    try {
        const response = await fetch(`${API_BASE_URL}/stock/prices/${ticker}?days=100`);
        
        if (response.ok) {
            const data = await response.json();
            realTimeData = data;
            
            // Update UI with fetched data
            displayRealTimeData(data);
            
            // Populate prices input
            const pricesInput = document.getElementById('pricesInput');
            if (pricesInput) {
                pricesInput.value = data.historical_prices.join('\n');
                document.getElementById('priceCount').textContent = data.historical_prices.length;
            }
            
            showToast(`Dados de ${data.company_name} carregados com sucesso!`, 'success');
            updateFetchStatus('success', `✅ Dados carregados: ${data.company_name}`);
        } else {
            const error = await response.json();
            showToast(error.detail || 'Erro ao buscar dados', 'error');
            updateFetchStatus('error', `❌ ${error.detail || 'Erro ao buscar dados'}`);
        }
    } catch (error) {
        console.error('Fetch error:', error);
        showToast('Erro de conexão. Verifique se a API está rodando.', 'error');
        updateFetchStatus('error', '❌ Erro de conexão com a API');
    } finally {
        showLoading(false);
    }
}

async function handleAutoPrediction() {
    const tickerInput = document.getElementById('tickerInput');
    const daysInput = document.getElementById('daysInput');
    const ticker = tickerInput?.value || 'PETR4';
    const days = parseInt(daysInput?.value || '5');
    
    showLoading(true);
    updateFetchStatus('loading', `Buscando dados e fazendo previsão para ${ticker}...`);
    
    try {
        const response = await fetch(
            `${API_BASE_URL}/stock/predict/${ticker}?days_history=100&days_forecast=${days}`
        );
        
        if (response.ok) {
            const data = await response.json();
            displayAutoPredictionResults(data);
            showToast(`Previsão para ${data.company_name} realizada com sucesso!`, 'success');
            updateFetchStatus('success', `✅ Previsão concluída: ${data.company_name}`);
        } else {
            const error = await response.json();
            showToast(error.detail || 'Erro ao fazer previsão', 'error');
            updateFetchStatus('error', `❌ ${error.detail || 'Erro ao fazer previsão'}`);
        }
    } catch (error) {
        console.error('Auto prediction error:', error);
        showToast('Erro de conexão. Verifique se a API está rodando.', 'error');
        updateFetchStatus('error', '❌ Erro de conexão com a API');
    } finally {
        showLoading(false);
    }
}

function displayRealTimeData(data) {
    const realTimeInfo = document.getElementById('realTimeInfo');
    if (!realTimeInfo) return;
    
    realTimeInfo.innerHTML = `
        <div class="realtime-header">
            <h4>📊 ${data.company_name} (${data.ticker})</h4>
            <span class="realtime-source">Fonte: ${data.data_source}</span>
        </div>
        <div class="realtime-grid">
            <div class="realtime-item">
                <span class="realtime-label">Preço Atual</span>
                <span class="realtime-value">R$ ${data.current_price.toFixed(2)}</span>
            </div>
            <div class="realtime-item">
                <span class="realtime-label">Período</span>
                <span class="realtime-value">${data.period_days} dias</span>
            </div>
            <div class="realtime-item">
                <span class="realtime-label">Mínimo</span>
                <span class="realtime-value">R$ ${Math.min(...data.historical_prices).toFixed(2)}</span>
            </div>
            <div class="realtime-item">
                <span class="realtime-label">Máximo</span>
                <span class="realtime-value">R$ ${Math.max(...data.historical_prices).toFixed(2)}</span>
            </div>
        </div>
        <div class="realtime-footer">
            <small>Atualizado: ${new Date(data.last_update).toLocaleString('pt-BR')}</small>
        </div>
    `;
    realTimeInfo.style.display = 'block';
}

function displayAutoPredictionResults(data) {
    const resultsDiv = document.getElementById('predictResults');
    const resultsGrid = document.getElementById('resultsGrid');
    
    // Build predictions array for chart
    const predictions = data.predictions.predicted_prices.map((price, idx) => ({
        dia: idx + 1,
        preco_previsto: price,
        variacao_pct: data.predictions.predicted_returns[idx].toFixed(2) + '%'
    }));
    
    resultsGrid.innerHTML = `
        <div class="result-header">
            <h4>📈 ${data.company_name} (${data.ticker})</h4>
            <span class="result-source">Dados em tempo real • ${data.data_source}</span>
        </div>
        <div class="result-item highlight">
            <div class="result-day">💰 Preço Atual</div>
            <div class="result-price">R$ ${data.current_price.toFixed(2)}</div>
            <div class="result-info">Último fechamento real</div>
        </div>
        ${predictions.map(p => `
            <div class="result-item">
                <div class="result-day">📅 Dia ${p.dia}</div>
                <div class="result-price">R$ ${p.preco_previsto.toFixed(2)}</div>
                <div class="result-variation ${parseFloat(p.variacao_pct) >= 0 ? 'positive' : 'negative'}">
                    ${parseFloat(p.variacao_pct) >= 0 ? '↑' : '↓'} ${p.variacao_pct}
                </div>
            </div>
        `).join('')}
        <div class="result-item summary" style="background: linear-gradient(135deg, rgba(99, 102, 241, 0.2), rgba(16, 185, 129, 0.2));">
            <div class="result-day">🎯 Preço Final Previsto</div>
            <div class="result-price">R$ ${data.predictions.final_predicted_price.toFixed(2)}</div>
            <div class="result-variation ${data.predictions.total_return_percent >= 0 ? 'positive' : 'negative'}">
                ${data.predictions.total_return_percent >= 0 ? '↑' : '↓'} ${data.predictions.total_return_percent.toFixed(2)}%
            </div>
        </div>
        <div class="result-indicators">
            <div class="indicator-item">
                <span class="indicator-label">RSI</span>
                <span class="indicator-value">${data.indicators.last_rsi}</span>
            </div>
            <div class="indicator-item">
                <span class="indicator-label">MACD Hist</span>
                <span class="indicator-value">${data.indicators.last_macd_hist}</span>
            </div>
            <div class="indicator-item">
                <span class="indicator-label">Tendência</span>
                <span class="indicator-value trend-${data.indicators.trend}">
                    ${data.indicators.trend === 'alta' ? '📈 Alta' : '📉 Baixa'}
                </span>
            </div>
            <div class="indicator-item">
                <span class="indicator-label">⏱️ Tempo</span>
                <span class="indicator-value">${data.model_info.prediction_time_ms.toFixed(0)}ms</span>
            </div>
        </div>
    `;
    
    resultsDiv.style.display = 'block';
    createCustomChart(predictions, data.current_price);
    
    // Scroll to results
    resultsDiv.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function updateFetchStatus(status, message) {
    const statusEl = document.getElementById('fetchStatus');
    if (!statusEl) return;
    
    statusEl.className = `fetch-status ${status}`;
    statusEl.textContent = message;
    statusEl.style.display = 'block';
}

// ========================================
// API Functions
// ========================================
async function checkApiStatus() {
    const statusEl = document.getElementById('apiStatus');
    
    try {
        const response = await fetch(`${API_BASE_URL}/health`);
        const data = await response.json();
        
        if (data.status === 'healthy') {
            statusEl.classList.add('online');
            statusEl.classList.remove('offline');
            statusEl.querySelector('span:last-child').textContent = 'API Online';
        }
    } catch (error) {
        statusEl.classList.add('offline');
        statusEl.classList.remove('online');
        statusEl.querySelector('span:last-child').textContent = 'API Offline';
    }
}

async function loadDashboardData() {
    try {
        // Get prediction
        const predictResponse = await fetch(`${API_BASE_URL}/predict`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ prices: SAMPLE_PRICES, ticker: 'PETR4' })
        });
        
        if (predictResponse.ok) {
            const predictData = await predictResponse.json();
            updateDashboardCards(predictData);
        }
        
        // Get indicators
        const indicatorsResponse = await fetch(`${API_BASE_URL}/indicators`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ prices: SAMPLE_PRICES, ticker: 'PETR4' })
        });
        
        if (indicatorsResponse.ok) {
            const indicatorsData = await indicatorsResponse.json();
            updateIndicators(indicatorsData);
        }
        
        // Get multiple predictions
        await loadDashboardPredictions();
        
    } catch (error) {
        console.error('Error loading dashboard data:', error);
        showToast('Erro ao carregar dados. Verifique se a API está rodando.', 'error');
    }
}

async function loadDashboardPredictions() {
    try {
        const response = await fetch(`${API_BASE_URL}/predict/multiple?days=${currentPredictionDays}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ prices: SAMPLE_PRICES, ticker: 'PETR4' })
        });
        
        if (response.ok) {
            const data = await response.json();
            dashboardData.predictions = data.previsoes;
            updatePredictionChart(data.previsoes, data.ultimo_preco_real);
        }
    } catch (error) {
        console.error('Error loading predictions:', error);
    }
}

async function loadModelInfo() {
    try {
        const response = await fetch(`${API_BASE_URL}/model/info`);
        
        if (response.ok) {
            const data = await response.json();
            updateModelInfo(data);
        }
    } catch (error) {
        console.error('Error loading model info:', error);
    }
}

async function handleCustomPrediction() {
    const pricesInput = document.getElementById('pricesInput');
    const tickerInput = document.getElementById('tickerInput');
    const daysInput = document.getElementById('daysInput');
    
    const prices = parsePrices(pricesInput.value);
    
    if (prices.length < 80) {
        showToast(`Dados insuficientes. Você inseriu ${prices.length} preços, mas são necessários pelo menos 80.`, 'error');
        return;
    }
    
    showLoading(true);
    
    try {
        const response = await fetch(`${API_BASE_URL}/predict/multiple?days=${daysInput.value}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ 
                prices: prices, 
                ticker: tickerInput.value || 'PETR4' 
            })
        });
        
        if (response.ok) {
            const data = await response.json();
            displayCustomResults(data);
            showToast('Previsão realizada com sucesso!', 'success');
        } else {
            const error = await response.json();
            showToast(error.detail || 'Erro ao fazer previsão', 'error');
        }
    } catch (error) {
        console.error('Prediction error:', error);
        showToast('Erro de conexão com a API', 'error');
    } finally {
        showLoading(false);
    }
}

// ========================================
// UI Update Functions
// ========================================
function updateDashboardCards(data) {
    document.getElementById('lastPrice').textContent = `R$ ${data.ultimo_preco_real.toFixed(2)}`;
    document.getElementById('predictedPrice').textContent = `R$ ${data.preco_previsto_amanha.toFixed(2)}`;
    
    const variationEl = document.getElementById('variation');
    const variationValue = parseFloat(data.variacao_prevista_pct);
    variationEl.textContent = data.variacao_prevista_pct;
    variationEl.className = 'variation ' + (variationValue >= 0 ? 'positive' : 'negative');
    variationEl.innerHTML = (variationValue >= 0 ? '↑ ' : '↓ ') + data.variacao_prevista_pct;
    
    document.getElementById('confidenceLevel').textContent = data.confianca;
}

function updateIndicators(data) {
    // RSI
    const rsiValue = data.rsi_14;
    document.getElementById('rsiValue').textContent = rsiValue.toFixed(2);
    document.getElementById('rsiMarker').style.left = `${rsiValue}%`;
    
    // MACD
    const macdValue = data.macd_histogram;
    document.getElementById('macdValue').textContent = macdValue.toFixed(4);
    
    const macdSignalEl = document.getElementById('macdSignal');
    if (macdValue > 0) {
        macdSignalEl.textContent = '📈 Momentum de Alta';
        macdSignalEl.className = 'macd-signal bullish';
    } else {
        macdSignalEl.textContent = '📉 Momentum de Baixa';
        macdSignalEl.className = 'macd-signal bearish';
    }
    
    // Indicators section
    document.getElementById('indRsi').textContent = rsiValue.toFixed(2);
    document.getElementById('indMacd').textContent = macdValue.toFixed(4);
    document.getElementById('indReturn').textContent = `${data.retorno_ultimo_dia}%`;
    document.getElementById('indAvgReturn').textContent = `${data.media_retornos_5d}%`;
}

function updateModelInfo(data) {
    const modelInfoEl = document.getElementById('modelInfo');
    modelInfoEl.innerHTML = `
        <div class="model-detail">
            <span class="model-detail-label">Nome</span>
            <span class="model-detail-value">${data.nome}</span>
        </div>
        <div class="model-detail">
            <span class="model-detail-label">Arquitetura</span>
            <span class="model-detail-value">${data.arquitetura}</span>
        </div>
        <div class="model-detail">
            <span class="model-detail-label">Janela Temporal</span>
            <span class="model-detail-value">${data.janela_temporal} dias</span>
        </div>
        <div class="model-detail">
            <span class="model-detail-label">Dados de Treino</span>
            <span class="model-detail-value">${data.dados_treinamento}</span>
        </div>
        <div class="model-detail">
            <span class="model-detail-label">Features</span>
            <span class="model-detail-value">${data.features.join(', ')}</span>
        </div>
    `;
}

function displayCustomResults(data) {
    const resultsDiv = document.getElementById('predictResults');
    const resultsGrid = document.getElementById('resultsGrid');
    
    resultsGrid.innerHTML = `
        <div class="result-item">
            <div class="result-day">Preço Atual</div>
            <div class="result-price">R$ ${data.ultimo_preco_real.toFixed(2)}</div>
        </div>
        ${data.previsoes.map(p => `
            <div class="result-item">
                <div class="result-day">Dia ${p.dia}</div>
                <div class="result-price">R$ ${p.preco_previsto.toFixed(2)}</div>
                <div class="result-variation ${parseFloat(p.variacao_pct) >= 0 ? 'positive' : 'negative'}">
                    ${p.variacao_pct}
                </div>
            </div>
        `).join('')}
        <div class="result-item" style="background: linear-gradient(135deg, rgba(99, 102, 241, 0.2), rgba(16, 185, 129, 0.2));">
            <div class="result-day">Variação Total</div>
            <div class="result-price">${data.variacao_total_pct}</div>
        </div>
    `;
    
    resultsDiv.style.display = 'block';
    createCustomChart(data.previsoes, data.ultimo_preco_real);
    
    // Scroll to results
    resultsDiv.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// ========================================
// Utility Functions
// ========================================
function parsePrices(input) {
    return input
        .split(/[\n,;]+/)
        .map(p => parseFloat(p.trim().replace(',', '.')))
        .filter(p => !isNaN(p) && p > 0);
}

function showLoading(show) {
    const overlay = document.getElementById('loadingOverlay');
    if (show) {
        overlay.classList.add('show');
    } else {
        overlay.classList.remove('show');
    }
}

function showToast(message, type = 'success') {
    const toast = document.getElementById('toast');
    const icon = toast.querySelector('.toast-icon');
    const msg = toast.querySelector('.toast-message');
    
    icon.textContent = type === 'success' ? '✅' : '❌';
    msg.textContent = message;
    toast.className = `toast ${type} show`;
    
    setTimeout(() => {
        toast.classList.remove('show');
    }, 4000);
}

// Refresh API status every 30 seconds
setInterval(checkApiStatus, 30000);
