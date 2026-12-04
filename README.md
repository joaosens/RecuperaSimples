# RecuperaSimples XML

## Overview

**RecuperaSimples XML** is a deterministic, high-throughput tax audit and credit recovery platform tailored for Brazilian commercial retailers under the **Simples Nacional (Annex I - Commerce)** regime. 

Under Brazilian tax legislation (Complementary Law 123/2006), retailers frequently pay duplicate taxes by misclassifying revenues from products subject to **Monophasic PIS/COFINS** and **ICMS-ST (Tax Substitution)** as standard commerce sales in PGDAS-D declarations. RecuperaSimples automates the auditing of fiscal electronic invoice batches (**NF-e 55** and **NFC-e 65**), cross-referencing product NCM, CFOP, and CSOSN codes against statutory tax tables, recalculating effective marginal rates, applying SELIC benchmark corrections, and generating audit-ready PGDAS-D rectification workbooks (`.xlsx`) and white-label legal-technical reports (`.pdf`).

---

## Core Architecture & Engineering Highlights

```
                    [ Next.js 14 Web Frontend ]
                                 |
                           (HTTPS / REST)
                                 v
                     [ FastAPI Application ]
                                 |
     +---------------------------+---------------------------+
     |                           |                           |
     v                           v                           v
[ Zip & XXE Guard ]     [ Tax Recovery Engine ]     [ Export Engine ]
- defusedxml parser     - Decimal Annex I Math      - OpenPyXL (PGDAS-D)
- Zip bomb inspection   - Monophasic NCM Matcher    - ReportLab (PDF)
- In-memory streaming   - SELIC Interest Rates      - White-Label Tenant
     |                           |                           |
     +---------------------------+---------------------------+
                                 |
                                 v
               [ SQLModel Engine (PostgreSQL / SQLite) ]
```

### 1. Ingestion Pipeline & Defensive Parsing
- **Streaming Zip Decompression Guard:** Prevents Zip Bomb / decompression exhaustion attacks by inspecting `zipfile.ZipFile` central headers before decompression, enforcing hard limits ($< 5,000$ files and $< 200\text{ MB}$ uncompressed).
- **Defused XML Parsing:** Parses incoming SEFAZ XML documents strictly using `defusedxml.ElementTree` to neutralize XML External Entity (XXE) and entity expansion (Billion Laughs) vulnerabilities.
- **Automated Expunction:** Filters out canceled invoices (`tp_nf`, `cStat != 100`) and out-of-scope operation types before calculation.

### 2. Deterministic Tax Recovery Engine
- **Strict Integer Cent Storage (`Zero-Float` Policy):** All monetary values in transit and at rest are modeled as integer cents (`int` / `BIGINT`, e.g., R$ 180,000.00 = `18000000`).
- **High-Precision Decimal Arithmetic:** Intermediate calculations for effective tax rates (Annex I brackets 1 through 6) and revenue-sharing splits (PIS, COFINS, ICMS) execute via Python's `decimal.Decimal` with 28-digit precision, rounded strictly via `ROUND_HALF_UP`.
- **Statutory Catalog Lookup:** Matches NCMs using prefix-tree indexing across high-volume retail sectors (pharmaceuticals, auto parts, beverage distributors, fuel retailers, perfumeries).

### 3. Multi-Tenancy & Paywall Verification
- Custom HMAC-SHA256 / PBKDF2 authentication with isolated tenant domains.
- Integration with instant payment webhooks (Mercado Pago PIX) featuring payload signature validation and automated dossier state transitions (`LOCKED` -> `PAID`).

---

## Tech Stack

### Backend
- **Runtime:** Python 3.11+
- **Framework:** FastAPI (RESTful API, Async Lifespan)
- **ORM & Data Layer:** SQLModel (SQLAlchemy 2.0 core), Alembic migrations, PostgreSQL / SQLite (zero-config local runtime)
- **Security & XML:** `defusedxml`, PBKDF2-HMAC-SHA256 password hashing, HS256 JWT tokens
- **Document Generation:** `openpyxl` (XLSX PGDAS-D rectification matrix), `reportlab` (technical audit briefs)

### Frontend
- **Framework:** Next.js 14 (App Router)
- **Language:** TypeScript 5 (Strict Mode)
- **Styling:** Tailwind CSS (Custom industrial/high-contrast design system)
- **UI Components & Icons:** Lucide React, Canvas QR Code rendering

### Infrastructure
- **Containers:** Multi-stage Dockerfiles (Alpine/Debian-slim base images)
- **Orchestration:** Docker Compose (development and production targets)

---

## Project Structure

```text
├── backend/
│   ├── app/
│   │   ├── api/                  # FastAPI router endpoints (audits, auth, exports, payments)
│   │   ├── models/               # SQLModel entities (AuditCase, Invoices, Tenant, Rules)
│   │   ├── modules/
│   │   │   ├── simples_recovery/ # Annex I effective rate engine & SELIC calculator
│   │   │   ├── tax_knowledge/    # NCM catalog & legal base mappings
│   │   │   └── xml_batch_ingest/ # Zip guard, defused parser & SEFAZ normalization
│   │   ├── schemas/              # Pydantic request/response transfer models
│   │   └── services_audit.py     # Core audit orchestrator
│   └── tests/                    # Deterministic test suite for fiscal calculations
├── frontend/
│   ├── src/app/                  # Next.js 14 pages and layouts
│   └── tailwind.config.ts        # Design tokens
├── sample_batches/               # Seed fiscal fixtures (Pharmacies, Auto Parts, Beverages)
└── docker-compose.yml            # Local development orchestration
```

---

## Quickstart

### Prerequisites
- Docker and Docker Compose, or Python 3.11+ and Node.js 18+.

### Running via Docker Compose

```bash
# Clone the repository
git clone https://github.com/your-org/recuperasimples.git
cd recuperasimples

# Boot backend and frontend services
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000`
- Interactive API Docs: `http://localhost:8000/docs`

### Local Manual Setup

1. **Backend:**
   ```bash
   cd backend
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000 --reload
   ```

2. **Frontend:**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

3. **Run Test Suite:**
   ```bash
   cd backend
   pytest -v tests/
   ```