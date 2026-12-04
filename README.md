# RecuperaSimples XML

## Overview
RecuperaSimples XML is a high‑throughput, deterministic platform that audits electronic fiscal invoice batches (NF‑e/NFC‑e) for Brazilian retailers under the Simples Nacional (Annex I – Commerce) regime. It detects mis‑allocated revenues, recalculates effective tax rates, applies SELIC correction factors and produces audit‑ready PGDAS‑D rectification workbooks (XLSX) and legal reports (PDF). The solution eliminates costly manual audits and unlocks hidden PIS/COFINS Monophase and ICMS‑ST credits.

## Tech Stack
- **Backend**: FastAPI (Python 3.11), SQLModel, Pydantic Settings, JWT HS256 authentication, PBKDF2‑SHA256 password hashing.
- **Database**: PostgreSQL (production) with fallback to SQLite for local development.
- **Frontend**: Next.js 14 (React 18) with TypeScript, TailwindCSS, QR‑code generation.
- **Containerisation**: Docker Compose (prod and dev profiles).
- **Security**: defusedxml for XML parsing, custom zip‑guard preventing XXE and zip‑bomb attacks, strict CORS handling.
- **Financial Precision**: All monetary values stored as integer cents; calculations performed with `decimal.Decimal` (≥28‑digit precision) and rounded using `ROUND_HALF_UP`.
- **Payments**: Mercado Pago integration (webhook verification, paywall for audit unlocking).

## Architecture & Core Features
1. **API Gateway (FastAPI)**
   - CORS middleware configurable via `CORS_ORIGINS`.
   - Lifespan event seeds NCM tax rules and validates Mercado Pago webhook secret.
   - Routes: authentication, audit case management, export generation, NCM tools, payments.
2. **Security Layer**
   - `zip_guard` validates uploaded ZIP files: max 5 000 entries, max uncompressed size defined by `MAX_ZIP_UNCOMPRESSED_MB`.
   - XML parsing via `defusedxml.ElementTree` eliminates external entity attacks.
3. **Tax Recovery Engine**
   - `modules.simples_recovery_engine.calculator` executes deterministic Simples Nacional calculations using Annex I tables and SELIC factors.
   - NCM classification (`monofasico_catalog`) and rule‑based tax sharing (ICMS, COFINS, PIS).
4. **Export Engine**
   - Generates XLSX workbooks with detailed tax breakdowns.
   - Generates PDF legal reports using templating (not shown but referenced).
5. **Authentication & Multi‑Tenant Isolation**
   - JWT tokens signed with `JWT_SECRET_KEY`.
   - Demo tenant/user auto‑seeded for quick onboarding.
6. **Data Persistence**
   - SQLModel models (`AuditCase`, `AuditedInvoice`, `AuditedSaleItem`, `AccountingTenant`, `NcmTaxRule`).
   - SQLite used for CI/tests; PostgreSQL for production with migration‑safe column additions.
7. **Developer Tooling**
   - `scripts/generate_fiscal_fixtures.py` creates deterministic ZIP/XML batches for testing.
   - Comprehensive unit tests (`backend/tests`) covering Annex I math, SELIC factor, XML parsing, and audit calculation.

## Quick Setup (Development)
```bash
# Clone repository
git clone https://github.com/yourorg/recuperasimples-xml.git && cd recuperasimples-xml

# Environment variables (example .env)
cat > .env <<EOF
POSTGRES_DB=recuperasimples
POSTGRES_USER=recuperasimples
POSTGRES_PASSWORD=recuperasimples
JWT_SECRET_KEY=supersecretkey
MERCADOPAGO_WEBHOOK_SECRET=your_webhook_secret
UNLOCK_PRICE_CENTS=100
EOF

# Start containers (SQLite backend by default)
docker compose up -d --build

# Backend API (available at http://localhost:8000)
# Frontend (available at http://localhost:3000)

# Run tests
cd backend && pytest -q
```

## Production Deployment
- Use `docker-compose.prod.yml` to spin up PostgreSQL and the FastAPI container.
- Configure external TLS termination (e.g., Traefik) and set `APP_DOMAIN` / `API_DOMAIN` to public hostnames.
- Provide real Mercado Pago credentials and enable webhook verification.
- Ensure `MAX_ZIP_UNCOMPRESSED_MB` and `MAX_ZIP_FILES` reflect infrastructure limits.

---
*All financial calculations are performed in integer cents with decimal‑based rounding to guarantee regulatory compliance and avoid floating‑point errors.*