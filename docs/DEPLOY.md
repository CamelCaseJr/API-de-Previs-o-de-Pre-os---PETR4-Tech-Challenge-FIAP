# 🐳 Guia de Deploy e Infraestrutura

## Visão Geral

Este documento descreve como fazer deploy da aplicação em diferentes ambientes usando Docker.

---

## Arquitetura de Deploy

```
                    ┌─────────────────────────────────┐
                    │           Internet              │
                    └───────────────┬─────────────────┘
                                    │
                    ┌───────────────▼─────────────────┐
                    │        Load Balancer            │
                    │         (opcional)              │
                    └───────────────┬─────────────────┘
                                    │
          ┌─────────────────────────┼─────────────────────────┐
          │                         │                         │
          ▼                         ▼                         ▼
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Nginx         │     │   FastAPI       │     │   Prometheus    │
│   (Frontend)    │     │   (API)         │     │   (Opcional)    │
│   Port: 3000    │     │   Port: 8000    │     │   Port: 9090    │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

---

## Deploy Local (Desenvolvimento)

### Pré-requisitos

- Docker 20.10+
- Docker Compose 2.0+
- 4GB RAM mínimo
- 10GB espaço em disco

### Instalação do Docker (Ubuntu/Debian)

```bash
# Atualizar pacotes
sudo apt-get update

# Instalar dependências
sudo apt-get install -y apt-transport-https ca-certificates curl gnupg lsb-release

# Adicionar chave GPG do Docker
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg

# Adicionar repositório
echo "deb [arch=amd64 signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# Instalar Docker
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

# Adicionar usuário ao grupo docker
sudo usermod -aG docker $USER
newgrp docker
```

### Executar Aplicação

```bash
# Clonar repositório
git clone https://github.com/CamelCaseJr/API-de-Previs-o-de-Pre-os---PETR4-Tech-Challenge-FIAP.git
cd API-de-Previs-o-de-Pre-os---PETR4-Tech-Challenge-FIAP

# Iniciar com script
./iniciar.sh

# Ou manualmente
docker compose up -d
```

---

## Estrutura Docker

### Dockerfile (API)

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# Instalar dependências do sistema
RUN apt-get update && apt-get install -y \
    gcc \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# Copiar e instalar dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar aplicação
COPY src/ ./src/
COPY models/ ./models/
COPY frontend/ ./frontend/

EXPOSE 8000 3000

ENV PYTHONUNBUFFERED=1
ENV TF_CPP_MIN_LOG_LEVEL=2

CMD ["python", "src/app.py"]
```

### Docker Compose

```yaml
version: '3.8'

services:
  api:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: petr4-api
    ports:
      - "8000:8000"
    volumes:
      - ./models:/app/models:ro
    environment:
      - PYTHONUNBUFFERED=1
      - TF_CPP_MIN_LOG_LEVEL=2
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
    networks:
      - petr4-network

  frontend:
    image: nginx:alpine
    container_name: petr4-frontend
    ports:
      - "3000:80"
    volumes:
      - ./frontend:/usr/share/nginx/html:ro
      - ./nginx.conf:/etc/nginx/conf.d/default.conf:ro
    depends_on:
      - api
    restart: unless-stopped
    networks:
      - petr4-network

networks:
  petr4-network:
    driver: bridge
```

---

## Deploy em Produção

### AWS (EC2)

```bash
# 1. Criar instância EC2 (t3.medium mínimo)

# 2. Conectar via SSH
ssh -i sua-chave.pem ubuntu@seu-ip

# 3. Instalar Docker
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker ubuntu

# 4. Clonar e executar
git clone https://github.com/CamelCaseJr/API-de-Previs-o-de-Pre-os---PETR4-Tech-Challenge-FIAP.git
cd API-de-Previs-o-de-Pre-os---PETR4-Tech-Challenge-FIAP
./iniciar.sh
```

### Google Cloud (GCE)

```bash
# 1. Criar VM (e2-medium mínimo)
gcloud compute instances create petr4-api \
    --machine-type=e2-medium \
    --image-family=ubuntu-2204-lts \
    --image-project=ubuntu-os-cloud

# 2. SSH na instância
gcloud compute ssh petr4-api

# 3. Seguir mesmos passos do EC2
```

### Azure (VM)

```bash
# 1. Criar grupo de recursos
az group create --name petr4-rg --location eastus

# 2. Criar VM
az vm create \
    --resource-group petr4-rg \
    --name petr4-vm \
    --image Ubuntu2204 \
    --size Standard_B2s \
    --admin-username azureuser \
    --generate-ssh-keys

# 3. Abrir portas
az vm open-port --port 8000 --resource-group petr4-rg --name petr4-vm
az vm open-port --port 3000 --resource-group petr4-rg --name petr4-vm --priority 1001
```

---

## Configurações de Produção

### Variáveis de Ambiente

```bash
# .env
PYTHONUNBUFFERED=1
TF_CPP_MIN_LOG_LEVEL=2
API_HOST=0.0.0.0
API_PORT=8000
WORKERS=4
LOG_LEVEL=info
```

### Docker Compose Produção

```yaml
# docker-compose.prod.yml
version: '3.8'

services:
  api:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: petr4-api
    ports:
      - "8000:8000"
    environment:
      - PYTHONUNBUFFERED=1
      - TF_CPP_MIN_LOG_LEVEL=2
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 4G
        reservations:
          cpus: '1'
          memory: 2G
    restart: always
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
```

### Nginx com SSL (HTTPS)

```nginx
# nginx-ssl.conf
server {
    listen 80;
    server_name seu-dominio.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name seu-dominio.com;

    ssl_certificate /etc/ssl/certs/seu-cert.pem;
    ssl_certificate_key /etc/ssl/private/sua-chave.pem;
    
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256;
    ssl_prefer_server_ciphers off;

    location / {
        root /usr/share/nginx/html;
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://api:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

---

## Monitoramento em Produção

### Prometheus + Grafana

```yaml
# docker-compose.monitoring.yml
version: '3.8'

services:
  prometheus:
    image: prom/prometheus:latest
    container_name: prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'

  grafana:
    image: grafana/grafana:latest
    container_name: grafana
    ports:
      - "3001:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana-storage:/var/lib/grafana

volumes:
  grafana-storage:
```

### prometheus.yml

```yaml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'petr4-api'
    static_configs:
      - targets: ['api:8000']
    metrics_path: '/monitoring/prometheus'
```

---

## Escalabilidade

### Horizontal Scaling com Docker Swarm

```bash
# Inicializar Swarm
docker swarm init

# Deploy stack
docker stack deploy -c docker-compose.yml petr4

# Escalar API
docker service scale petr4_api=3
```

### Kubernetes (K8s)

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: petr4-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: petr4-api
  template:
    metadata:
      labels:
        app: petr4-api
    spec:
      containers:
      - name: api
        image: petr4-api:latest
        ports:
        - containerPort: 8000
        resources:
          limits:
            memory: "2Gi"
            cpu: "1000m"
          requests:
            memory: "1Gi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
---
apiVersion: v1
kind: Service
metadata:
  name: petr4-api-service
spec:
  selector:
    app: petr4-api
  ports:
  - port: 80
    targetPort: 8000
  type: LoadBalancer
```

---

## Backup e Recuperação

### Backup dos Modelos

```bash
# Criar backup
tar -czvf models-backup-$(date +%Y%m%d).tar.gz models/

# Restaurar backup
tar -xzvf models-backup-20260109.tar.gz
```

### Backup dos Logs

```bash
# Copiar logs dos containers
docker logs petr4-api > api-logs-$(date +%Y%m%d).log 2>&1
```

---

## Troubleshooting

### Container não inicia

```bash
# Ver logs
docker logs petr4-api

# Verificar status
docker ps -a

# Inspecionar container
docker inspect petr4-api
```

### Porta em uso

```bash
# Encontrar processo
lsof -i :8000

# Matar processo
kill -9 <PID>
```

### Memória insuficiente

```bash
# Ver uso de memória
docker stats

# Limpar recursos não usados
docker system prune -a
```

### Rebuild forçado

```bash
# Rebuild sem cache
docker compose build --no-cache

# Recriar containers
docker compose up -d --force-recreate
```

---

## Checklist de Produção

- [ ] HTTPS configurado
- [ ] Firewall configurado
- [ ] Logs centralizados
- [ ] Monitoramento ativo
- [ ] Alertas configurados
- [ ] Backup automático
- [ ] Rate limiting implementado
- [ ] Autenticação habilitada
- [ ] Variáveis de ambiente seguras
- [ ] Imagens Docker otimizadas
