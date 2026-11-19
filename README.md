# RecuperaSimples XML

Motor determinístico de auditoria e recuperação de créditos de **PIS/COFINS Monofásico** e **ICMS-ST** para empresas do **Simples Nacional (Anexo I — Comércio)** a partir de lotes `.ZIP` / `.XML` de **NF-e (Modelo 55)**, **NFC-e (Modelo 65)** e eventos de cancelamento (`110111`).

---

## Como Subir Localmente (2 Comandos)

### 1. Backend (FastAPI + SQLite offline-ready na porta `:8000`)

```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000
```

*(Caso ainda não tenha criado o ambiente virtual: `uv venv --python 3.12 backend/.venv` e `uv pip install --python backend/.venv/Scripts/python.exe -e "backend[dev]"`)*

### 2. Frontend (Next.js 14 App Router na porta `:3000`)

```powershell
cd frontend
npm run dev
```

Ou suba ambos via Docker Compose na raiz do repositório:

```bash
docker compose up --build
```

---

## Arquitetura e Garantias de Engenharia

1. **Zero Ponto Flutuante (`float`) para Dinheiro e Tributos:**
   - Todos os valores financeiros são persistidos e trafegados na API como inteiros em **centavos** (`BIGINT`).
   - Cálculos de alíquota efetiva, repartição de tributos e juros SELIC usam `decimal.Decimal` com precisão de 28 dígitos e arredondamento `ROUND_HALF_UP`.
2. **Segurança XML/ZIP:**
   - Parsing exclusivamente via `defusedxml.ElementTree` com `forbid_dtd=True`, `forbid_entities=True` e `forbid_external=True` (bloqueando XXE e Billion Laughs).
   - `zip_guard.py` inspeciona cabeçalhos de `ZipFile` antes da extração (bloqueia $> 5.000$ arquivos, path traversal, $> 200\text{ MB}$ descomprimidos e razão de compressão suspeita $> 100\times$).
3. **Paywall Cavalo de Troia Server-Side:**
   - Quando `is_unlocked == False`, `GET /api/public/audits/{public_token}` retorna os totais reais consolidados e apenas os **2 primeiros grupos NCM completos** para conferência matemática. Os demais itens ficam mascarados no servidor (`****.**.**`) e os endpoints `/export-xlsx` e `/export-pdf` retornam **`HTTP 402 Payment Required`**.
4. **Zero LLM na Classificação Fiscal:**
   - Catálogo determinístico com **66 regras federais reais** em `backend/app/modules/tax_knowledge_base/monofasico_catalog.py` cobrindo Bebidas Frias, Farmácia/Medicamentos, Perfumaria/Higiene, Autopeças/Pneus/Baterias e Combustíveis/GLP, com controles negativos expressos (ex.: enxaguatório bucal `3306.90.00` = Tributação Normal).

---

## Matemática da LC 123/2006 — Anexo I (Comércio)

Dado o faturamento acumulado em 12 meses ($\text{RBT12}_{\text{cents}}$), a alíquota efetiva ($A_{\text{ef}}$) é calculada exatamente por:

$$
A_{\text{ef}} =
\begin{cases}
0{,}04, & \text{se } \text{RBT12} \le \text{R\$ } 180.000,00 \\
\dfrac{(\text{RBT12} \times A_{\text{nom}}) - PD}{\text{RBT12}}, & \text{se } \text{R\$ } 180.000,01 \le \text{RBT12} \le \text{R\$ } 4.800.000,00
\end{cases}
$$

As frações efetivas de recuperação sobre a base líquida mensal ($V_{\text{item}} = V_{\text{prod}} + V_{\text{frete}} + V_{\text{seg}} + V_{\text{outro}} - V_{\text{desc}}$) são:

- $\tau_{\text{PIS}} = A_{\text{ef}} \times P_{\text{PIS}}$
- $\tau_{\text{COFINS}} = A_{\text{ef}} \times P_{\text{COFINS}}$
- $\tau_{\text{ICMS}} = A_{\text{ef}} \times P_{\text{ICMS}}$ *(na 6ª faixa, acima do sublimite de R\$ 3,6M, $P_{\text{ICMS}} = 0\%$)*

O crédito principal apurado em cada competência $m$ é atualizado pela soma das taxas **SELIC** mensais a partir do mês seguinte ao vencimento do DAS até o mês anterior ao pedido, acrescido de $1{,}00\%$ no mês da restituição.

---

## Como Plugar um Gateway Real de Pix (AbacatePay / Asaas / Stripe)

No ambiente local, `POST /api/public/audits/{public_token}/unlock` libera o dossiê imediatamente para validação ponta a ponta. Para produção:

1. **Crie a cobrança Pix no checkout:** no frontend (`PaywallBlurTable.tsx`) ou em uma nova rota `POST /api/public/audits/{public_token}/checkout`, gere um QR Code Pix na **AbacatePay**, **Asaas** ou **Stripe**, enviando `metadata: { "public_token": audit.public_token }` e o valor `audit.unlock_price_cents`.
2. **Valide o Webhook assinado no Backend:** crie uma rota `POST /api/webhooks/pix` que valide a assinatura HMAC / token secreto do provedor (`ABACATEPAY_WEBHOOK_SECRET`, `ASAAS_ACCESS_TOKEN` ou `stripe.Webhook.construct_event`), extraia `public_token` do evento de pagamento confirmado (`billing.paid` / `PAYMENT_RECEIVED` / `checkout.session.completed`) e então execute a atualização `audit_case.is_unlocked = True` + `unlocked_at = datetime.now(timezone.utc)`.
3. **Bloqueie o desbloqueio direto sem pagamento:** em produção (`ENVIRONMENT=production`), restrinja `POST /api/public/audits/{public_token}/unlock` apenas a cupons internos autenticados ou remova-o em favor exclusivo do webhook assinado.
