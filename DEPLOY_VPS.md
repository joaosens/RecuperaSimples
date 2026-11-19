# Guia de Deploy em Produção (VPS Ubuntu + Docker Compose + PostgreSQL 16 + Caddy HTTPS)

Este guia contém os comandos exatos para colocar o **RecuperaSimples XML** em produção em uma VPS **Ubuntu 22.04 / 24.04 LTS** com TLS automático (Let's Encrypt via Caddy), PostgreSQL 16 isolado em rede interna e integração Pix/Cartão com o Mercado Pago.

---

## 1. Pré-requisitos e DNS

Antes de iniciar os containers, configure dois registros DNS do tipo **`A`** no seu provedor apontando para o **IP público IPv4** da VPS:

| Subdomínio | Tipo | Destino |
| :--- | :--- | :--- |
| `app.seudominio.com.br` (`APP_DOMAIN`) | `A` | `<IP_DA_VPS>` |
| `api.seudominio.com.br` (`API_DOMAIN`) | `A` | `<IP_DA_VPS>` |

> O Caddy precisa que as portas **80** e **443** alcancem a VPS com o DNS já propagado para emitir os certificados Let's Encrypt automaticamente.

---

## 2. Atualização do Sistema e Swap de 4 GB

Conecte via SSH na VPS (`ssh root@<IP_DA_VPS>`) e execute:

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y curl git ca-certificates gnupg ufw
```

Crie e torne permanente um arquivo de **Swap de 4 GB** (essencial para builds Docker do Next.js e picos de memória):

```bash
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab

# Ajusta swappiness para priorizar RAM e usar swap apenas sob pressão
sudo sysctl vm.swappiness=10
echo 'vm.swappiness=10' | sudo tee -a /etc/sysctl.conf

# Confirme os 4 GB ativos
free -h
swapon --show
```

---

## 3. Firewall UFW (SSH + HTTP/HTTPS para Caddy)

Libere apenas SSH, HTTP (desafio ACME / redirecionamento) e HTTPS (TCP + UDP/HTTP3):

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 443/udp
sudo ufw --force enable
sudo ufw status verbose
```

---

## 4. Instalação do Docker Engine e Docker Compose Plugin

Instale os pacotes oficiais do repositório Docker para Ubuntu:

```bash
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

sudo systemctl enable --now docker
docker --version
docker compose version
```

---

## 5. Clone do Projeto e Configuração de `.env.prod`

Clone o repositório em `/opt/recuperasimples-xml` e prepare o arquivo `.env.prod`:

```bash
sudo mkdir -p /opt/recuperasimples-xml
sudo chown -R "$USER":"$USER" /opt/recuperasimples-xml
git clone <URL_DO_REPOSITORIO> /opt/recuperasimples-xml
cd /opt/recuperasimples-xml

cp .env.prod.example .env.prod
chmod 600 .env.prod
```

Gere segredos aleatórios criptográficos para substituir os placeholders do `.env.prod`:

```bash
echo "POSTGRES_PASSWORD=$(openssl rand -hex 24)"
echo "JWT_SECRET_KEY=$(openssl rand -hex 32)"
echo "PAYMENT_WEBHOOK_SECRET=$(openssl rand -hex 32)"
echo "MERCADOPAGO_WEBHOOK_SECRET=$(openssl rand -hex 32)"
```

Edite `.env.prod` (`nano .env.prod`) preenchendo:
- `APP_DOMAIN`, `API_DOMAIN`, `ACME_EMAIL`
- `POSTGRES_PASSWORD`, `JWT_SECRET_KEY`, `PAYMENT_WEBHOOK_SECRET`, `MERCADOPAGO_WEBHOOK_SECRET`
- `MERCADOPAGO_ACCESS_TOKEN` (token de produção `APP_USR-...` do painel Mercado Pago Developers)

---

## 6. Validação e Subida da Stack de Produção

Valide a renderização do Compose com as variáveis do `.env.prod` e faça o build + startup:

```bash
cd /opt/recuperasimples-xml

docker compose --env-file .env.prod -f docker-compose.prod.yml config -q
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --build
```

> O `backend` aguardará o healthcheck `pg_isready` do `postgres`, e o `frontend` / `caddy` iniciarão em seguida após o `backend` responder em `/api/health`.

---

## 7. Verificação de Saúde e TLS Automático

Verifique o status dos containers, logs do Caddy e endpoints HTTPS:

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml ps
docker compose --env-file .env.prod -f docker-compose.prod.yml logs -f caddy backend
```

Em seguida teste externamente (substituindo pelos seus domínios reais):

```bash
curl -fsS https://api.seudominio.com.br/api/health
curl -I https://app.seudominio.com.br
```

Esperado: `{"status":"ok"}` na API e `HTTP/2 200` com certificado Let's Encrypt válido no frontend.

---

## 8. Configuração do Webhook no Mercado Pago

Embora cada cobrança Pix e Cartão já envie `notification_url` automaticamente para:

```text
https://<API_DOMAIN>/api/payments/webhook?token=<MERCADOPAGO_WEBHOOK_SECRET>
```

você também pode cadastrar essa mesma URL na seção **Webhooks** do aplicativo no **Mercado Pago Developers**, marcando o evento **`Pagamentos` (`payment`)**.

---

## 9. Rotinas Operacionais (Atualização e Backup PostgreSQL)

### Atualizar a aplicação após novo push

```bash
cd /opt/recuperasimples-xml
git pull origin main
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --build
docker image prune -f
```

### Backup e Restore do PostgreSQL

```bash
# Backup (dump SQL comprimido)
docker compose --env-file .env.prod -f docker-compose.prod.yml exec -T postgres \
  pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" | gzip > "backup_$(date +%Y%m%d_%H%M%S).sql.gz"

# Restore (exemplo)
gunzip -c backup_YYYYMMDD_HHMMSS.sql.gz | \
  docker compose --env-file .env.prod -f docker-compose.prod.yml exec -T postgres \
  psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"
```
