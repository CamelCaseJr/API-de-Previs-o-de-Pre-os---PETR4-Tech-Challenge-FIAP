#!/bin/bash
#===============================================================================
#  Script para Parar a Aplicação de Previsão de Preços PETR4
#===============================================================================

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

echo -e "${CYAN}"
echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║     🛢️  Parando API de Previsão de Preços - PETR4             ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Diretório do script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Determinar comando do compose
if docker compose version &> /dev/null; then
    COMPOSE_CMD="docker compose"
else
    COMPOSE_CMD="docker-compose"
fi

echo -e "${YELLOW}🛑 Parando containers...${NC}"
$COMPOSE_CMD down

echo -e "${GREEN}✅ Aplicação parada com sucesso!${NC}"
echo ""
echo -e "Para iniciar novamente, execute: ${CYAN}./iniciar.sh${NC}"
