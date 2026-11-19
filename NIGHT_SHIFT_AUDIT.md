# NIGHT_SHIFT_AUDIT — RecuperaSimples-XML

**Data:** 2026-11-18  
**Escopo:** Hardening de Segurança e Parsers SEFAZ, Correções Matemáticas/TypeScript e Upgrades Comerciais Multi-Tenant (`JWT`, Carteira Contábil, Paywall `HTTP 402` + Webhooks Asaas/Stripe + Pix Dev, PDF White-Label `fpdf2`).

---

## 1. Bugs Corrigidos & Hardening de Segurança / Parsers

### 1.1 Segurança contra XXE, Zip Bombs & Path Traversal
- **Stream-Reading e Hardening de `.ZIP` ([zip_guard.py](file:///C:/Sens/Projects/RecuperaSimples-XML/backend/app/modules/xml_batch_ingestor/zip_guard.py)):**
  - Corrigida falha no filtro `_is_unsafe_member_path` onde nomes como `"C:/evil.xml"` (sem contrabarra) não eram bloqueados. Agora rejeita incondicionalmente `":"`, bytes nulos `\x00`, caracteres de controle, `..` e links simbólicos POSIX (`0o120000`).
  - Bloqueio explícito de arquivos compactados aninhados (`.zip`, `.gz`, `.tar`, `.tgz`, `.7z`, `.rar`, `.bz2`) e limite estrito de entradas totais no ZIP (`<= max_files * 2`).
  - Substituída divisão em `float` na checagem de taxa de compressão por comparação inteira pura (`file_size > compress_size * 100` e checagem de `compress_size == 0`).
- **Stream Upload e Limite em XMLs Avulsos ([routes_audits.py](file:///C:/Sens/Projects/RecuperaSimples-XML/backend/app/api/routes_audits.py), [services_audit.py](file:///C:/Sens/Projects/RecuperaSimples-XML/backend/app/services_audit.py)):**
  - Uploads agora são lidos em chunks de 64 KB com teto de `200 MB` (`HTTP 413` imediato).
  - Enforçado limite agregado de `5.000` arquivos e `200 MB` também para múltiplos `.xml` enviados fora de `.zip`.
  - Validação de `company_name` não vazio (`HTTP 422`).

### 1.2 Encodings Brasileiros & Casos Extremos Fiscais (`NF-e` / `NFC-e`)
- **Normalização de Encoding ([nfe_nfce_parser.py](file:///C:/Sens/Projects/RecuperaSimples-XML/backend/app/modules/xml_batch_ingestor/nfe_nfce_parser.py)):**
  - Adicionado `decode_xml_bytes_safe` suportando `UTF-8` (com/sem BOM `\xef\xbb\xbf`), `CP1252` e `ISO-8859-1`, reescrevendo prolog `encoding="..."` divergente e removendo caracteres de controle C1 (`\x7f-\x9f`) antes do `DefusedET.fromstring(..., forbid_dtd=True, forbid_entities=True, forbid_external=True)`.
- **Contingência, Cancelamentos & Denegadas/Inutilizadas:**
  - Corrigido bug que descartava notas autorizadas fora do prazo (`cStat == "150"`, muito comum em NFC-e em contingência). Agora aceita `cStat in {"100", "150"}`.
  - Notas cujo `<infProt><cStat>` indica cancelamento (`101`, `151`, `155`, `218`) passam a ser contabilizadas como canceladas expurgadas.
  - Suporte a eventos de Cancelamento por Substituição (`tpEvento == "110112"`) além de `110111`, envelopes em lote (`<envEvento>`, `<retEnvEvento>`), rejeição de cancelamentos indeferidos (`cStat` fora de `135/136/155`, ex: `501`), descarte de inutilizações (`inutNFe`/`procInutNFe`) e notas de ajuste/devolução (`finNFe` `3`/`4`).

### 1.3 Precisão Matemática, Tipagem & Exportadores
- **Conciliação Centavo a Centavo XLSX vs. Web/PDF ([xlsx_pgdas.py](file:///C:/Sens/Projects/RecuperaSimples-XML/backend/app/modules/dossier_exporter/xlsx_pgdas.py)):**
  - Corrigida divergência na aba `Memoria_Por_NCM`, que somava estimativas pré-arredondadas por item enquanto a UI e o PDF calculavam sobre a base agrupada do NCM. Agora ambos utilizam a mesma base agrupada e `Decimal(..., ROUND_HALF_UP)`.
- **Formatadores Frontend Zero-Float ([formatters.ts](file:///C:/Sens/Projects/RecuperaSimples-XML/frontend/src/lib/formatters.ts)):**
  - Removido `.toFixed(2)` em `calculateAnexo1Preview` e corrigido arredondamento `BigInt` half-up para 4 casas decimais.
  - Corrigido `parseBrlInputToCents` para aceitar ponto decimal (`150000.00`) sem multiplicar por 100.
- **CORS & Erros UI ([main.py](file:///C:/Sens/Projects/RecuperaSimples-XML/backend/app/main.py), [page.tsx](file:///C:/Sens/Projects/RecuperaSimples-XML/frontend/src/app/page.tsx), [ncm/page.tsx](file:///C:/Sens/Projects/RecuperaSimples-XML/frontend/src/app/tools/ncm/page.tsx)):**
  - Exposto header `Content-Disposition` no CORS para downloads autenticados via `fetch`.
  - Tratamento explícito de erros de rede/API na Home e na ferramenta gratuita de NCM.

---

## 2. Upgrades Comerciais Implementados

1. **Multi-Tenancy (`tenant_id`) & Autenticação JWT Stdlib ([auth.py](file:///C:/Sens/Projects/RecuperaSimples-XML/backend/app/auth.py), [routes_auth.py](file:///C:/Sens/Projects/RecuperaSimples-XML/backend/app/api/routes_auth.py)):**
   - Tabelas `accounting_tenants` e `tenant_users` com hashing `PBKDF2-HMAC-SHA256` (210.000 iterações) e tokens RFC 7519 `HS256` sem dependências C externas.
   - Rotas `/api/auth/register`, `/api/auth/login`, `/api/auth/demo-login` (botão **"Entrar com Conta Demo Populada"** em 1 clique no header), `/api/auth/me` (`HTTP 401` quando sem/inválido JWT), `/api/tenant/branding` e isolamento cross-tenant com `HTTP 403 Forbidden`.
   - Migração SQLite idempotente em [db.py](file:///C:/Sens/Projects/RecuperaSimples-XML/backend/app/db.py).
2. **Painel "Visão Geral da Carteira Contábil" ([AccountingPortfolioPanel.tsx](file:///C:/Sens/Projects/RecuperaSimples-XML/frontend/src/components/AccountingPortfolioPanel.tsx), `GET /api/tenant/portfolio`):**
   - Consolidação de CNPJs únicos auditados pelo escritório, total em R$ recuperável, contagem de dossiês `PAID` vs pendentes, filtros por status/CNPJ e acesso direto ao relatório.
3. **Paywall Real (`HTTP 402`), Ciclo `PAID`, Webhook Asaas/Stripe & Simulador Pix Dev ([routes_payments.py](file:///C:/Sens/Projects/RecuperaSimples-XML/backend/app/api/routes_payments.py), [PaywallBlurTable.tsx](file:///C:/Sens/Projects/RecuperaSimples-XML/frontend/src/components/PaywallBlurTable.tsx)):**
   - Libera KPIs totais + 2 grupos NCM completos; mascara demais NCMs e competências no servidor e bloqueia `/export-xlsx` e `/export-pdf` com `HTTP 402` até status `PAID`.
   - Endpoints `POST /api/public/audits/{token}/checkout` (`PENDING_PIX` com payload EMV), `POST /api/webhooks/payments` (Asaas `PAYMENT_CONFIRMED`/`PAYMENT_RECEIVED` e Stripe `checkout.session.completed` autenticados via `hmac.compare_digest` -> `401` se inválido) e `POST /api/public/audits/{token}/simulate-pix` (botão **"Simular Confirmação Pix (Dev)"**).
4. **Dossiê Executivo White-Label PDF ([pdf_opinion.py](file:///C:/Sens/Projects/RecuperaSimples-XML/backend/app/modules/dossier_exporter/pdf_opinion.py)):**
   - Corrigida preservação de símbolos nativos `§`, `º`, `ª` em ISO-8859-1 e transliteração de caracteres especiais (`—`, `–`, `€`, `…`, `•`, `→`).
   - Cabeçalho, box de responsabilidade técnica, rodapé e metadados do PDF configuráveis com **Nome e CNPJ do Escritório Contábil** (`/api/tenant/branding`, `/api/public/audits/{token}/white-label` e UI inline).

---

## 3. Resultados da Validação Obrigatória

- **`pytest -v` (Backend):** `17 passed, 0 failed` (cobrindo matemática Anexo I, catálogo NCM, ingestão/XXE/Zip Bomb, multi-tenancy JWT, isolamento `403`, Paywall `402` + webhooks Asaas/Stripe + Pix Dev, White-Label PDF, conciliação XLSX cent-exata, encodings `CP1252`/`UTF-8-BOM`, `cStat=150`/`101`/`301`, `110112`, e scan AST Zero-Float).
- **`tsc --noEmit` & `npm run build` (Frontend):** `Exit code 0` — zero erros de tipagem TypeScript ou build Next.js 14.2.35 (`5/5` páginas geradas).
