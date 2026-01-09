# Dockerfile para API de Previsão de Preços PETR4
FROM python:3.12-slim

# Definir diretório de trabalho
WORKDIR /app

# Instalar dependências do sistema
RUN apt-get update && apt-get install -y \
    gcc \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements e instalar dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código da aplicação
COPY src/ ./src/
COPY models/ ./models/
COPY frontend/ ./frontend/

# Expor portas (API: 8000, Frontend: 3000)
EXPOSE 8000 3000

# Variáveis de ambiente
ENV PYTHONUNBUFFERED=1
ENV TF_CPP_MIN_LOG_LEVEL=2

# Comando para iniciar a aplicação
CMD ["python", "src/app.py"]
