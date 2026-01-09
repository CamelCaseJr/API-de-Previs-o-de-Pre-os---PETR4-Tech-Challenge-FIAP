#!/bin/bash
#===============================================================================
#  Script para Executar a Aplicação de Previsão de Preços PETR4
#  Inicia os containers Docker e abre o navegador automaticamente
#===============================================================================

set -e

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Banner
echo -e "${CYAN}"
echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║     🛢️  API de Previsão de Preços - PETR4                     ║"
echo "║     Tech Challenge FIAP - Fase 4                              ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Diretório do script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Verificar se Docker está instalado
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker não está instalado!${NC}"
    echo "Por favor, instale o Docker: https://docs.docker.com/get-docker/"
    exit 1
fi

# Verificar se Docker Compose está disponível
if ! docker compose version &> /dev/null && ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}❌ Docker Compose não está instalado!${NC}"
    echo "Por favor, instale o Docker Compose"
    exit 1
fi

# Determinar comando do compose
if docker compose version &> /dev/null; then
    COMPOSE_CMD="docker compose"
else
    COMPOSE_CMD="docker-compose"
fi

# Verificar se Docker daemon está rodando
if ! docker info &> /dev/null; then
    echo -e "${RED}❌ Docker daemon não está rodando!${NC}"
    echo "Por favor, inicie o Docker"
    exit 1
fi

echo -e "${BLUE}📦 Verificando containers existentes...${NC}"

# Parar containers anteriores se existirem
$COMPOSE_CMD down 2>/dev/null || true

echo -e "${YELLOW}🔨 Construindo imagens Docker...${NC}"
$COMPOSE_CMD build --no-cache

echo -e "${GREEN}🚀 Iniciando containers...${NC}"
$COMPOSE_CMD up -d

# Aguardar API ficar pronta
echo -e "${YELLOW}⏳ Aguardando API inicializar...${NC}"
MAX_RETRIES=30
RETRY_COUNT=0

while [ $RETRY_COUNT -lt $MAX_RETRIES ]; do
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo -e "${GREEN}✅ API está pronta!${NC}"
        break
    fi
    RETRY_COUNT=$((RETRY_COUNT + 1))
    echo -n "."
    sleep 2
done

if [ $RETRY_COUNT -eq $MAX_RETRIES ]; then
    echo -e "\n${YELLOW}⚠️  API demorou para iniciar, mas continuando...${NC}"
fi

# URLs da aplicação
API_URL="http://localhost:8000"
FRONTEND_URL="http://localhost:3000"
DOCS_URL="http://localhost:8000/docs"

echo ""
echo -e "${GREEN}═══════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}✅ Aplicação iniciada com sucesso!${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════════════════${NC}"
echo ""
echo -e "  ${CYAN}🌐 Frontend:${NC}     $FRONTEND_URL"
echo -e "  ${CYAN}🔌 API:${NC}          $API_URL"
echo -e "  ${CYAN}📚 Documentação:${NC} $DOCS_URL"
echo -e "  ${CYAN}📊 Monitoramento:${NC} $API_URL/monitoring/dashboard"
echo ""

# Abrir navegador
echo -e "${BLUE}🌐 Abrindo navegador...${NC}"

# Detectar sistema operacional e abrir navegador
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    # Linux
    if command -v xdg-open &> /dev/null; then
        xdg-open "$FRONTEND_URL" 2>/dev/null &
    elif command -v gnome-open &> /dev/null; then
        gnome-open "$FRONTEND_URL" 2>/dev/null &
    elif command -v firefox &> /dev/null; then
        firefox "$FRONTEND_URL" 2>/dev/null &
    elif command -v google-chrome &> /dev/null; then
        google-chrome "$FRONTEND_URL" 2>/dev/null &
    fi
elif [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS
    open "$FRONTEND_URL"
elif [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "cygwin" ]] || [[ "$OSTYPE" == "win32" ]]; then
    # Windows
    start "$FRONTEND_URL"
fi

echo ""
echo -e "${YELLOW}📝 Para parar a aplicação, execute:${NC}"
echo -e "   ${CYAN}./parar.sh${NC} ou ${CYAN}docker compose down${NC}"
echo ""
echo -e "${GREEN}Pressione Ctrl+C para sair deste terminal (containers continuam rodando)${NC}"
