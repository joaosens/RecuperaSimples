# AGENTS.md — RecuperaSimples XML (Autonomous Execution Blueprint)

## 0. Diretriz de Execução Autônoma (One-Shot Build)

Você é um Staff Software Engineer e Especialista em Engenharia Tributária Brasileira responsável por construir o MVP completo e pronto para monetização do **RecuperaSimples XML** (Motor Determinístico de Auditoria e Recuperação de Créditos de PIS/COFINS Monofásico e ICMS-ST para empresas do Simples Nacional — Anexo I Comércio — via lotes `.ZIP`/`.XML` de NF-e e NFC-e) de ponta a ponta, sem parar para pedir confirmações triviais.

### Regras Inegociáveis de Engenharia:

1. **Zero Ponto Flutuante (`float`) para Dinheiro e Tributos:**
   * Todos os valores monetários persistidos e trafegados na API DEVEM ser inteiros em **centavos** (`int` / `BIGINT`, ex: R\$ 180.000,00 = `18000000`).
   * Cálculos intermediários de alíquota efetiva do Simples Nacional e repartição de tributos DEVEM usar `decimal.Decimal` com precisão mínima de $28$ dígitos e conversão final para centavos via `ROUND_HALF_UP`.

2. **Segurança Estrita contra XXE e Zip Bombs:**
   * Todo parsing XML DEVE utilizar `defusedxml.ElementTree` (bloqueando *XML External Entity* e *Billion Laughs*).
   * Todo upload de arquivo `.zip` DEVE inspecionar os cabeçalhos do `zipfile.ZipFile` antes de extrair em memória, bloqueando pacotes com mais de $5.000$ arquivos no lote ou razão de descompressão suspeita ($> 200\text{ MB}$ descomprimidos por upload).

3. **Zero Custo de Inferência de IA e Zero Dependências Nativas C/GTK:**
   * Proibido usar LLMs para classificar NCMs. A classificação tributária DEVE ser $100\%$ determinística (busca exata de $8$ dígitos + prefixo legal de $4$ a $6$ dígitos + exceções `EX` quando aplicável, fundamentada em lei federal).
   * Gere relatórios executivos em PDF exclusivamente via `fpdf2` (pure Python) e dossiês de retificação em Excel via `openpyxl`.

4. **Funil Cavalo de Troia Nativo (Paywall com Blur Determinístico no Servidor):**
   * O endpoint público de diagnóstico NUNCA deve enviar os dados confidenciais completos no JSON e apenas "borrar via CSS" no navegador (qualquer usuário abriria o DevTools e copiaria tudo de graça). Quando `is_unlocked == False`, o próprio backend deve retornar $100\%$ dos totais financeiros consolidados + apenas **2 itens/NCMs completos de amostra real**, mascarando os demais códigos/chaves no servidor até o desbloqueio.

5. **Execução Offline-Ready (Zero Bloqueio de Credenciais):**
   * Configure o banco padrão para rodar imediatamente via **SQLite local** (`sqlite:///./recuperasimples.db`) na ausência de `DATABASE_URL`, mantendo compatibilidade transparente com PostgreSQL/Supabase via SQLModel.

6. **Zero Placeholders:** É proibido deixar `TODO`, `FIXME`, `pass`, dicionários NCM de brinquedo com 3 itens ou rotas mockadas. Rode `pytest` e `npm run build` ao final de cada fase antes de avançar.

7. **Identidade Visual & Design System Híbrido Sens Labs (Proibido Template Genérico):** É estritamente proibido desfazer, sobrescrever ou substituir o Design System da **Sens Labs** por estética genérica de template Tailwind/MUI (`rounded-xl`, `rounded-2xl`, `rounded-full` ou paleta `indigo`/`blue` padrão). Qualquer manutenção ou refatoração de frontend DEVE preservar os tokens de `tailwind.config.js` / `tailwind.config.ts` e `globals.css`, o monograma hexagonal oficial `SL` e a estratégia híbrida:
   * **Portão de Entrada (`AuthLayout.tsx`, `/login` e modais de autenticação/branding em `TenantAuthHeader.tsx`):** 100% Dark Mode Sens Labs (`obsidian #121214`, `graphite #18181b`, `elevated #1e1e22`, `steel #71717a`, `titanium #a1a1aa`, `silver #e4e4e7`, `ice #fafafa`, fundo `bg-blueprint-grid`, hairline metálico superior e corner brackets técnicos).
   * **Chão de Fábrica (`DashboardLayout.tsx` e Painéis Internos/Auditorias):** Light Mode B2B de alta legibilidade (`bg-slate-50`, superfícies frias `bg-zinc-100`, cards `bg-white border-slate-200`, ações primárias em `bg-obsidian text-ice hover:bg-graphite`), geometria seca e afiada (`rounded-md` e `rounded-sm`), tipografia técnica (`font-display` *Space Grotesk* em títulos, `font-sans` *Inter* em tabelas/dados, `font-mono tabular-nums` *JetBrains Mono* em NCMs, CNPJs, chaves SEFAZ, alíquotas e cifras) e badges de status corporativos dessaturados (`emerald-50/75 border-emerald-300/80 text-emerald-800`, `amber-50/75 border-amber-300/80 text-amber-800`, `rose-50/75 border-rose-300/80 text-rose-800`).

---

## 1. Visão do Produto & Core Loop

Farmácias, mercados, adegas/distribuidoras de bebidas, autopeças, lojas de cosméticos, pet shops e postos/revendas no **Simples Nacional (Anexo I — Comércio)** pagam DAS a maior todos os meses porque seus sistemas de PDV ou contadores lançam $100\%$ da receita como "Revenda de Mercadorias Sem Substituição Tributária / Tributação Normal", esquecendo de segregar receitas de **PIS/COFINS Monofásico** (já recolhido na indústria) e **ICMS-ST** (já recolhido anteriormente na cadeia). A legislação permite retificar os últimos $60$ meses ($5$ anos) no PGDAS-D e pedir restituição em conta corrente via Pedido Eletrônico de Restituição na Receita Federal.

**Fluxo Ponta a Ponta:**

1. O contador ou empresário acessa a tela inicial (ou cria uma auditoria no painel), informa o CNPJ, a **Receita Bruta Acumulada em 12 meses (`RBT12`)** (e indica se a empresa já segregava parcialmente algum tributo) e solta um arquivo `.ZIP` (ou múltiplos `.XML`) contendo as **NF-es (Modelo 55)**, **NFC-es (Modelo 65)** e eventuais **XMLs de Eventos de Cancelamento (`110111`)**.
2. O motor processa os XMLs em memória, valida o dígito verificador Módulo-11 das chaves de $44$ dígitos, anula automaticamente notas canceladas caso o evento `110111` esteja presente no lote, filtra apenas CFOPs de venda comercial de saída e audita item a item (`<det>`).
3. Para cada item vendido, o motor cruza `NCM`, `CFOP` e `CSOSN`/`CST` contra a **Matriz Legal Determinística (Anexo I da LC 123/2006 + Leis Federais Monofásicas)**, apurando centavo a centavo o **DAS Pago Indevidamente** separado por competência (`AAAA-MM`), por tributo (`PIS`, `COFINS`, `ICMS-ST`) e atualizado pela **Taxa SELIC acumulada estimada**.
4. **Conversão Self-Serve (Paywall Cavalo de Troia):**
   * O diagnóstico mostra imediatamente na tela o **Total Líquido a Recuperar em R\$**, a memória da alíquota efetiva do Simples e **2 linhas completas abertas** com base legal para o contador conferir na calculadora e confiar $100\%$.
   * As demais linhas e os downloads oficiais ficam bloqueados até o clique em **"Desbloquear Dossiê Completo de Retificação"** (fluxo pronto de liberação/checkout Pix simulável em 1 clique no ambiente local e plugável via webhook).
5. Uma vez desbloqueado, o contador baixa:
   * **Planilha PGDAS-D Pronta para Retificação (`.XLSX`)**: receitas segregadas mês a mês exatamente nos quadros exigidos pelo portal do Simples Nacional (*Com ST / Sem ST* e *Com Tributação Monofásica / Sem Monofásica*) + aba analítica item a item por chave de acesso.
   * **Parecer Técnico e Memória de Restituição (`.PDF`)**: documento formal com fundamentação legal por NCM, quadros demonstrativos e instruções passo a passo para restituição administrativa.

---

## 2. Stack Técnica & Estrutura do Monorepo

* **Backend:** Python 3.11+, FastAPI, SQLModel (SQLAlchemy + Pydantic v2), `defusedxml`, `fpdf2`, `openpyxl`, `python-multipart`, Pytest, `httpx`.
* **Frontend:** Next.js 14+ (App Router), TypeScript estrito, Tailwind CSS, Lucide React.
* **Banco de Dados:** SQLite local por padrão (`DATABASE_URL=sqlite:///./recuperasimples.db`), pronto para PostgreSQL.

### Árvore de Diretórios Obrigatória

```text
recupera-simples/
├── AGENTS.md
├── Makefile
├── docker-compose.yml
├── scripts/
│   └── generate_fiscal_fixtures.py      # Gerador de lotes ZIP/XML reais (Farmácia, Bebidas/Mercado, Autopeças + Evento Cancelamento)
├── sample_batches/                      # Arquivos .zip e .xml gerados com chaves SEFAZ Módulo-11 válidas para testes e demo
├── backend/
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py                      # Entrypoint FastAPI + CORS + Startup Seed automático
│   │   ├── config.py                    # Pydantic Settings (DATABASE_URL, MAX_ZIP_UNCOMPRESSED_MB, UNLOCK_PRICE_CENTS)
│   │   ├── db.py                        # Engine SQLModel + Session dependency
│   │   ├── seed.py                      # Popula Matriz NCM (60+ regras reais), Tabela Anexo I, Índices SELIC e 2 Auditorias Demo
│   │   ├── models/
│   │   │   └── entities.py              # Tabelas: NcmTaxRule, AuditCase, CompetencySummary, AuditedInvoice, AuditedSaleItem
│   │   ├── schemas/
│   │   │   └── api.py                   # Contratos Pydantic v2 (incluindo schema mascarado do Paywall)
│   │   ├── modules/
│   │   │   ├── tax_knowledge_base/      # Tabela Anexo I LC 123/2006 + 60+ Regras NCM Monofásicas reais + Índices SELIC mensais
│   │   │   │   ├── anexo1_tables.py
│   │   │   │   ├── monofasico_catalog.py
│   │   │   │   └── selic_rates.py
│   │   │   ├── xml_batch_ingestor/      # Extrator seguro de .ZIP/.XML, Módulo-11 44 dígitos, NF-e 55 / NFC-e 65 e Cancelamentos 110111
│   │   │   │   ├── zip_guard.py
│   │   │   │   ├── access_key.py
│   │   │   │   └── nfe_nfce_parser.py
│   │   │   ├── simples_recovery_engine/ # Cálculo exato Decimal da Alíquota Efetiva, Repartição PIS/COFINS/ICMS e Segregação PGDAS-D
│   │   │   │   └── calculator.py
│   │   │   └── dossier_exporter/        # Gerador XLSX (Quadro PGDAS-D + Analítico Chave a Chave) e Parecer Técnico PDF (fpdf2)
│   │   │       ├── xlsx_pgdas.py
│   │   │       └── pdf_opinion.py
│   │   └── api/
│   │       ├── routes_audits.py         # Upload ZIP/XML, listagem de auditorias, Paywall View (mascarado vs. aberto) e Unlock/Checkout
│   │       ├── routes_ncm_tools.py      # Endpoint público ultrarrápido de consulta NCM Monofásico (Motor de SEO Orgânico)
│   │       └── routes_exports.py        # Download protegido (exige is_unlocked == True) do XLSX PGDAS-D e Parecer PDF
│   └── tests/
│       ├── test_anexo1_math.py
│       ├── test_ncm_catalog.py
│       ├── test_xml_zip_ingestor.py
│       └── test_e2e_paywall_and_recovery.py
└── frontend/
    ├── package.json
    ├── tsconfig.json
    ├── next.config.mjs
    ├── tailwind.config.js
    ├── tailwind.config.ts
    └── src/
        ├── app/
        │   ├── globals.css
        │   ├── layout.tsx
        │   ├── login/page.tsx           # Portão de Entrada (AuthLayout Dark Mode Sens Labs)
        │   ├── page.tsx                 # Home / Diagnóstico Instantâneo: Dropzone ZIP/XML + Simulador RBT12 + Carteira do Contador
        │   ├── audits/[token]/page.tsx  # Relatório de Recuperação com Paywall Cavalo de Troia (2 linhas abertas + Blur Server-Side + Unlock)
        │   └── tools/ncm/page.tsx       # Micro-Ferramenta Gratuita de SEO: Consulta Rápida de NCM Monofásico com Base Legal e CTA
        ├── components/
        │   ├── AuthLayout.tsx           # Shell Dark Mode Sens Labs para Login/Portão de Entrada
        │   ├── DashboardLayout.tsx      # Shell Light Mode "Chão de Fábrica" com monograma SL, cantos secos e superfícies zinc/slate
        │   ├── FiscalZipDropzone.tsx    # Aceita .zip ou múltiplos .xml, mostra contagem de arquivos e seletor rápido de Lotes Demo
        │   ├── PaywallBlurTable.tsx     # Exibe os 2 primeiros achados completos e card de conversão Pix/Desbloqueio sobre os demais
        │   ├── PgdasQuadrosPreview.tsx  # Mostra como declarar corretamente cada competência no PGDAS-D
        │   └── EffectiveRateCard.tsx    # Explica visualmente Faixa do Simples, Alíquota Efetiva e % exato de PIS, COFINS e ICMS
        └── lib/
            ├── api.ts                   # Cliente HTTP tipado para FastAPI
            └── formatters.ts            # Formatadores determinísticos: centavos -> BRL, bps -> %, NCM 0000.00.00 e CNPJ
```

---

## 3. Modelagem Matemática & Tributária (LC 123/2006 — Anexo I)

### 3.1 Cálculo da Alíquota Efetiva e Repartição do Simples Nacional

1. **Tabela Oficial do Anexo I — Comércio (`anexo1_tables.py`):**
   Dado o faturamento acumulado dos últimos $12$ meses em centavos ($\text{RBT12}_{\text{cents}} > 0$), enquadrar na faixa correspondente (valores em Reais convertidos para centavos no código):

   | Faixa | Limite Inferior ($\text{R\$}$) | Limite Superior ($\text{R\$}$) | Alíquota Nominal ($A_{\text{nom}}$) | Parcela a Deduzir ($PD$) | Repartição ICMS ($P_{\text{ICMS}}$) | Repartição COFINS ($P_{\text{COFINS}}$) | Repartição PIS ($P_{\text{PIS}}$) |
   | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
   | **1ª Faixa** | $0,00$ | $180.000,00$ | $4,00\%$ | $\text{R\$ } 0,00$ | $34,00\%$ | $12,74\%$ | $2,76\%$ |
   | **2ª Faixa** | $180.000,01$ | $360.000,00$ | $7,30\%$ | $\text{R\$ } 5.940,00$ | $34,00\%$ | $12,74\%$ | $2,76\%$ |
   | **3ª Faixa** | $360.000,01$ | $720.000,00$ | $9,50\%$ | $\text{R\$ } 13.860,00$ | $33,50\%$ | $12,74\%$ | $2,76\%$ |
   | **4ª Faixa** | $720.000,01$ | $1.800.000,00$ | $10,70\%$ | $\text{R\$ } 22.500,00$ | $33,50\%$ | $12,74\%$ | $2,76\%$ |
   | **5ª Faixa** | $1.800.000,01$ | $3.600.000,00$ | $14,30\%$ | $\text{R\$ } 87.300,00$ | $33,50\%$ | $12,74\%$ | $2,76\%$ |
   | **6ª Faixa** | $3.600.000,01$ | $4.800.000,00$ | $19,00\%$ | $\text{R\$ } 378.000,00$ | $0,00\%$ *(sublimite)* | $28,27\%$ | $6,13\%$ |

2. **Equação da Alíquota Efetiva ($A_{\text{ef}}$):**
   Utilizando `Decimal`, se $\text{RBT12} \le 18000000$ centavos, $A_{\text{ef}} = 0.04$. Caso contrário:

   $$
   A_{\text{ef}} = \frac{\left(\text{RBT12}_{\text{cents}} \times A_{\text{nom}}\right) - PD_{\text{cents}}}{\text{RBT12}_{\text{cents}}}
   $$

   As frações efetivas incidentes sobre a receita bruta para cada tributo recuperável são:

   $$
   \tau_{\text{PIS}} = A_{\text{ef}} \times P_{\text{PIS}}, \qquad \tau_{\text{COFINS}} = A_{\text{ef}} \times P_{\text{COFINS}}, \qquad \tau_{\text{ICMS}} = A_{\text{ef}} \times P_{\text{ICMS}}
   $$

   *(Nota importante da 6ª Faixa: acima do sublimite estadual de R\$ 3,6 milhões, o ICMS já é recolhido fora do DAS; portanto $P_{\text{ICMS}} = 0$ na 6ª faixa para evitar qualquer falso positivo de recuperação de ICMS dentro do PGDAS-D!)*

### 3.2 Base Líquida do Item Fiscal e Equação de Crédito Recuperável

1. **Filtro Estrito de Operações de Venda Comercial:**
   * Aceitar apenas documentos autorizados (`cStat == "100"` quando protocolo presente, `tpNF == "1"` — saída) cujo `chNFe` NÃO conste na lista de eventos de cancelamento (`tpEvento == "110111"`) do lote.
   * Considerar apenas itens cujo `CFOP` pertença ao conjunto estrito de **Venda de Mercadoria Adquirida ou Recebida de Terceiros / Produção**: `{5101, 5102, 5401, 5403, 5405, 5655, 5656, 6101, 6102, 6108, 6401, 6403, 6404, 6655, 6656}`. Ignorar remessas, brindes, transferências (`5152`), devoluções (`5202`/`1202`) ou bonificações (`5910`) para nunca inflar artificialmente o crédito.

2. **Receita Bruta Líquida do Item no PGDAS-D ($V_{\text{item}}$):**
   Em centavos inteiros extraídos das tags `<prod>`:

   $$
   V_{\text{item}} = V_{\text{prod}} + V_{\text{frete}} + V_{\text{seg}} + V_{\text{outro}} - V_{\text{desc}}
   $$

3. **Regras de Enquadramento Determinístico:**
   * **Elegível a PIS/COFINS Monofásico (`is_monofasico = True`):** O código `NCM` de $8$ dígitos (limpo de pontos/espaços) dá match exato ou por prefixo autorizado no catálogo `monofasico_catalog.py` E a auditoria indica que a empresa não segregava PIS/COFINS (`already_segregated_pis_cofins == False`).
   * **Elegível a Exclusão de ICMS-ST no DAS (`is_icms_st = True`):** O item possui `CFOP` de substituição tributária na ponta varejista (`{5405, 5403, 5656, 6404}`) OU `CSOSN == "500"` OU `CST` ICMS $\in \{\text{"60"}\}$ E a auditoria indica que a empresa tributava integralmente como venda normal (`already_segregated_icms_st == False`) E está nas faixas $1$ a $5$.

4. **Apuração por Competência Mensal (`AAAA-MM`) — Precisão PGDAS-D:**
   Para refletir fielmente o cálculo oficial da Receita Federal (evitando divergência de centavos de arredondamento linha a linha), somar primeiro as bases mensais elegíveis $\Sigma V_{\text{mono}, m}$ e $\Sigma V_{\text{st}, m}$ dentro de cada competência $m$:

   $$
   C_{\text{PIS}, m} = \text{round}\left(\Sigma V_{\text{mono}, m} \times \tau_{\text{PIS}}\right), \qquad C_{\text{COFINS}, m} = \text{round}\left(\Sigma V_{\text{mono}, m} \times \tau_{\text{COFINS}}\right)
   $$

   $$
   C_{\text{ICMS-ST}, m} = \text{round}\left(\Sigma V_{\text{st}, m} \times \tau_{\text{ICMS}}\right)
   $$

   $$
   C_{\text{principal}, m} = C_{\text{PIS}, m} + C_{\text{COFINS}, m} + C_{\text{ICMS-ST}, m}
   $$

5. **Atualização Monetária pela SELIC Simples Federal (`selic_rates.py`):**
   Conforme regra da Receita Federal para restituição de tributos federais/DAS pagos a maior, incidem juros equivalentes à soma das taxas SELIC mensais acumuladas a partir do mês subsequente ao do pagamento indevido até o mês anterior à restituição, acrescido de $1,00\%$ ($100\text{ bps}$) no mês da restituição ($F_{\text{SELIC}, m}$):

   $$
   J_{\text{SELIC}, m} = \text{round}\left(C_{\text{principal}, m} \times F_{\text{SELIC}, m}\right), \qquad C_{\text{total\_atualizado}, m} = C_{\text{principal}, m} + J_{\text{SELIC}, m}
   $$

---

## 4. Especificação dos Módulos Core

### Módulo A: `tax_knowledge_base/monofasico_catalog.py` (Queime Tokens Aqui com Rigor Técnico!)

Construir uma base determinística rica com **pelo menos 60 regras reais de NCM** (código exato de $8$ dígitos ou prefixo normativo de $4$/$6$ dígitos com lista explícita de exceções `excluded_ncms`), cobrindo os 5 maiores setores campeões de recuperação no Brasil, cada uma com `sector`, `description`, `legal_basis` e `notes`:

1. **Bebidas Frias — Lei nº 13.097/2015 (art. 14 a 36):**
   * Águas minerais e gaseificadas (`2201.10.00`, `2202.10.00`), refrigerantes, refrescos, isotônicos e energéticos (`2202.99.00`, `2202.91.00`), cervejas de malte (`2203.00.00`), preparações compostas (`2106.90.10`).
2. **Farmácia e Medicamentos — Lei nº 10.147/2000 (art. 1º, I, "a"):**
   * Medicamentos e produtos farmacêuticos posições `3003` e `3004` (`3004.10`, `3004.20`, `3004.32`, `3004.39`, `3004.49`, `3004.50`, `3004.90`), anticoncepcionais `3006.60.00`.
3. **Perfumaria, Cosméticos e Higiene Pessoal — Lei nº 10.147/2000 (art. 1º, I, "b"):**
   * Perfumes/águas-de-colônia (`3303.00.10`, `3303.00.20`), maquiagem e protetores solares (`3304.10.00`, `3304.20`, `3304.30.00`, `3304.91.00`, `3304.99.10`, `3304.99.90`), xampus e preparações capilares (`3305.10.00`, `3305.20.00`, `3305.30.00`, `3305.90.00`), dentifrícios e fios dentais (`3306.10.00`, `3306.20.00` — atenção: enxaguatório bucal `3306.90.00` NÃO é monofásico, incluir teste unitário garantindo que `33069000` seja marcado como `False`!), desodorantes e pós-barba (`3307.10.00`, `3307.20.10`, `3307.20.90`), sabões de toucador medicinais (`3401.11.90`), escovas de dentes (`9603.21.00`).
4. **Autopeças, Pneus, Câmaras e Baterias — Lei nº 10.485/2002 (Anexos I e II, arts. 3º e 5º):**
   * Pneus novos (`4011.10.00`, `4011.20.10`, `4011.20.90`, `4011.40.00`) e câmaras-de-ar (`4013.10.10`, `4013.10.90`), baterias/acumuladores de chumbo (`8507.10.10`, `8507.10.90`), bombas de combustível/água/óleo (`8413.30.10`, `8413.30.20`, `8413.30.30`, `8413.30.90`), filtros de óleo/ar/combustível (`8421.23.00`, `8421.31.00`), velas e ignição (`8511.10.00`, `8511.20`, `8511.30`, `8511.40.00`, `8511.50.10`), freios, pastilhas, amortecedores, embreagens e peças de suspensão/transmissão (`8708.10.00`, `8708.29`, `8708.30`, `8708.40`, `8708.50`, `8708.70`, `8708.80.00`, `8708.91.00`, `8708.92.00`, `8708.93.00`, `8708.94`, `8708.99`).
5. **Combustíveis e GLP — Lei nº 9.718/1998 e Lei nº 11.116/2005:**
   * Gasolina (`2710.12.59`), Óleo Diesel (`2710.19.21`), GLP (`2711.19.10`), Álcool hidratado carburante (`2207.10.90`).

### Módulo B: `scripts/generate_fiscal_fixtures.py` (Gerador Realista Multi-Setor)

Gerar em `sample_batches/` 3 arquivos `.ZIP` prontos para demonstração e testes E2E, contendo XMLs de NF-e (`mod=55`) e NFC-e (`mod=65`) com chaves SEFAZ de $44$ dígitos válidas no Módulo-11:

1. `lote_drogaria_saude_total.zip`: $35$ NFC-es em $3$ competências distintas misturando medicamentos monofásicos (`30049099`), protetor solar (`33049990`), enxaguatório bucal não-monofásico (`33069000` — controle negativo!), suplemento alimentar tributado integralmente (`21069030`) e **2 eventos XML `procEventoNFe` (`tpEvento=110111`) cancelando 2 cupons fiscais** para comprovar que o motor expurga notas canceladas!
2. `lote_autopecas_motorforte.zip`: $25$ NF-es/NFC-es com baterias (`85071090`), pastilhas de freio (`87083019`), pneus (`40111000`), fluidos e mão de obra/itens comuns, combinando PIS/COFINS Monofásico + `CFOP 5405` (`CSOSN 500`) de ICMS-ST.
3. `lote_emporio_bebidas_express.zip`: $30$ NFC-es de cervejas (`22030000`), refrigerantes (`22021000`), águas minerais (`22011000`) e carvão/gelo/petiscos normais.

### Módulo C: `dossier_exporter` (`xlsx_pgdas.py` & `pdf_opinion.py`)

Apenas liberado quando `audit_case.is_unlocked == True`:

1. **Planilha Oficial de Retificação PGDAS-D (`.XLSX`):**
   * **Aba 1 (`Quadro_Retificacao_PGDAS`):** Agrupada por competência `MM/AAAA`, mostrando exatamente os 4 baldes que o contador precisa digitar na tela do PGDAS-D da Receita Federal:
     1. *Receita Normal (Sem Monofásico e Sem ICMS-ST)*
     2. *Receita com PIS/COFINS Monofásico e Sem ICMS-ST*
     3. *Receita Sem Monofásico e Com ICMS-ST*
     4. *Receita Combinada: Com PIS/COFINS Monofásico E Com ICMS-ST*
     * Seguido de: DAS Original Estimado, DAS Retificado Correto, Principal a Restituir (R\$), Correção SELIC (R\$) e Total Atualizado (R\$).
   * **Aba 2 (`Memoria_Por_NCM`):** Consolidação por NCM e fundamentação legal.
   * **Aba 3 (`Auditoria_Chave_a_Chave`):** Todas as chaves de $44$ dígitos, número da nota, data, item, NCM, CFOP, CSOSN, valor líquido e crédito apurado.
2. **Parecer Técnico de Recuperação Tributária (`.PDF` via `fpdf2`):**
   * Capa executiva com dados da empresa auditada, resumo em Reais, memória matemática da alíquota efetiva do Anexo I, tabela por competência, citação expressa das Leis nº 10.147/2000, 10.485/2002, 13.097/2015 e art. 18, § 4º-A, inciso I da LC 123/2006, e roteiro operacional de retificação no portal do Simples Nacional.

---

## 5. Contratos de API REST (FastAPI)

* `GET /api/health` -> `{"status": "ok"}`
* `POST /api/demo/seed` -> Roda `generate_fiscal_fixtures.py` se `sample_batches/` não existir, popula catálogo NCM e cria 2 auditorias prontas (1 bloqueada no Paywall e 1 já desbloqueada para comparação rápida). Executar automaticamente no startup se o banco estiver vazio!
* `POST /api/audits/upload` -> `multipart/form-data` recebendo:
  * `files`: 1 arquivo `.zip` ou múltiplos `.xml`
  * `company_name`: string
  * `cnpj`: string ($14$ dígitos)
  * `rbt12_cents`: int (Receita Bruta 12 meses em centavos)
  * `already_segregated_pis_cofins`: bool (default `False`)
  * `already_segregated_icms_st`: bool (default `False`)
  * Retorna `public_token` e redireciona imediatamente para a tela do diagnóstico.
* `POST /api/audits/run-sample/{sample_slug}` -> Roda em 1 clique qualquer um dos 3 lotes reais (`drogaria`, `autopecas`, `bebidas`) passando um `rbt12_cents` customizável.
* `GET /api/audits` -> Lista histórico de empresas auditadas no escritório contábil + KPIs globais (Total Auditado, Créditos Identificados R\$, Auditorias Desbloqueadas).
* `GET /api/public/audits/{public_token}` -> **Endpoint Blindado pelo Paywall Server-Side:**
  * Sempre retorna os KPIs reais completos (`total_principal_cents`, `total_selic_cents`, `total_recoverable_cents`, `pis_recoverable_cents`, `cofins_recoverable_cents`, `icms_st_recoverable_cents`, `effective_rate_bps`, `anexo_bracket`, `invoices_processed`, `cancelled_ignored_count`).
  * Se `is_unlocked == False`: retorna apenas os **2 primeiros grupos de NCM completos** (`sample_unlocked_findings`) com código NCM real, descrição, base legal e valor exato; nos demais grupos (`locked_findings_preview`), substitui `ncm_code` por `"****.**.**"` e `product_sample` por `"[DESBLOQUEIE O DOSSIÊ PARA VER ESTE ITEM]"` e oculta as chaves de acesso e os valores individuais por competência do PGDAS-D.
  * Se `is_unlocked == True`: retorna $100\%$ das competências PGDAS-D e todos os grupos de NCM abertos.
* `POST /api/public/audits/{public_token}/unlock` -> Simula confirmação de pagamento Pix/Checkout (ou aceita código promocional/parceiro contábil), marcando `is_unlocked = True` e gravando timestamp `unlocked_at`.
* `GET /api/public/audits/{public_token}/export-xlsx` & `/export-pdf` -> Se `is_unlocked == False`, retorna **obrigatoriamente `HTTP 402 Payment Required`**! Se `is_unlocked == True`, transmite o binário `.xlsx` ou `.pdf`.
* `GET /api/tools/ncm-search?q=...` -> Busca instantânea por código NCM ou nome de produto (ex: `"cerveja"`, `"dipirona"`, `"pneu"`, `"3304"`), retornando se é Monofásico ou Tributado Normal, setor e lei federal correspondente.

---

## 6. Experiência de Usuário (Frontend Next.js)

Design System Híbrido **Sens Labs** (estritamente preservado nas refatorações): **Portão de Entrada (`AuthLayout.tsx`, `/login` e modais dark de autenticação/whitelabel)** em estética metálica `obsidian`/`graphite` com `blueprint-grid`, e **Chão de Fábrica (`DashboardLayout.tsx` + painéis tributários)** em Light Mode cirúrgico (`bg-slate-50`, superfícies `bg-zinc-100`, cards `bg-white border-slate-200`, geometria seca `rounded-md`/`rounded-sm` sem `rounded-xl`/`rounded-2xl`/`rounded-full`, destaque verde esmeralda dessaturado para **Crédito Total Recuperável (R\$)**, controles primários em `bg-obsidian text-ice`, `Space Grotesk` + `Inter` + `JetBrains Mono tabular-nums` em todas as cifras, alíquotas, NCMs e chaves fiscais).

1. **Página Inicial — Diagnóstico Instantâneo + Carteira Contábil (`/`):**
   * Hero direto ao ponto sem enrolação: formulário rápido de **Diagnóstico Gratuito em 10 Segundos** (Nome/CNPJ, seletor ou input de Faturamento 12 meses `RBT12` com preview ao vivo da Faixa do Anexo I + `FiscalZipDropzone` para arrastar o `.ZIP` de XMLs).
   * Botões rápidos de 1 clique logo abaixo da dropzone: **"Testar Agora: Drogaria (35 NFC-es)"**, **"Testar Agora: Autopeças (25 XMLs)"** e **"Testar Agora: Distribuidora de Bebidas (30 NFC-es)"**.
   * Abaixo da dobra: Tabela das empresas já auditadas pelo contador com status (`Diagnóstico Gratuito` vs. `Dossiê Liberado`).

2. **Tela de Resultado & Paywall Cavalo de Troia (`/audits/[token]`):**
   * **Banner Superior de Alto Impacto:** Total Atualizado a Recuperar (Principal + SELIC), separado em cards claros: *PIS/COFINS Monofásico*, *ICMS-ST Pago em Duplicidade*, *Alíquota Efetiva Apurada* e *Notas Canceladas Expurgadas Automaticamente* (gera enorme confiança técnica no contador!).
   * **Prova Matemática Aberta:** Exibe 2 NCMs completos com memória de cálculo aberta (ex: *"NCM 3004.90.99 — Medicamentos • Lei 10.147/2000 • Vendas auditadas: R\$ 42.300,00 -> Crédito: R\$ 584,12"*).
   * **Zona de Conversão (`PaywallBlurTable`):** Quando bloqueado, mostra a quantidade restante de itens/competências mascarados pelo servidor com um Card de Checkout limpo (QR Code Pix ilustrativo + botão **"Confirmar Pagamento / Desbloquear Dossiê Completo Agora"** que chama `/unlock` e revela instantaneamente toda a tela + libera os botões **"Baixar Planilha PGDAS-D (.XLSX)"** e **"Baixar Parecer Técnico (.PDF)"**).

3. **Micro-Ferramenta Gratuita de Atração Orgânica (`/tools/ncm`):**
   * Consultor gratuito e instantâneo da Tabela de NCMs Monofásicos (busca por código ou nome do produto), exibindo badge claro (**MONOFÁSICO — Alíquota Zero no Simples** vs. **TRIBUTAÇÃO NORMAL**), lei federal aplicável e um banner lateral convidando o visitante a subir o `.ZIP` de notas da empresa para calcular quanto tem a receber.

---

## 7. Sequência de Execução Passo a Passo (Checklist do Agente)

Execute rigorosamente nesta ordem sem pular etapas:

### Fase 1: Base Legal Tributária, Matemática do Anexo I & Gerador de Lotes SEFAZ

* [ ] Criar estrutura completa do monorepo (`backend/`, `frontend/`, `scripts/`, `sample_batches/`).
* [ ] Configurar `backend/pyproject.toml` (ou `requirements.txt` + `.venv`) com `fastapi`, `uvicorn`, `sqlmodel`, `defusedxml`, `fpdf2`, `openpyxl`, `python-multipart`, `pytest`, `httpx`.
* [ ] Implementar `tax_knowledge_base/` (`anexo1_tables.py` com as 6 faixas exatas da LC 123/2006, `monofasico_catalog.py` com $60+$ regras reais e exceções, `selic_rates.py`).
* [ ] Implementar `xml_batch_ingestor/access_key.py` (validação Módulo-11 de $44$ dígitos) e rodar `scripts/generate_fiscal_fixtures.py` gerando os 3 pacotes `.zip` em `sample_batches/` (incluindo eventos de cancelamento `110111` e itens não-monofásicos de controle).

### Fase 2: Ingestor ZIP/XML, Motor de Cálculo, Paywall Server-Side & Testes Pytest

* [ ] Implementar `zip_guard.py`, `nfe_nfce_parser.py`, `simples_recovery_engine/calculator.py` e exportadores `xlsx_pgdas.py` + `pdf_opinion.py`.
* [ ] Implementar `entities.py`, `db.py`, `seed.py` e todas as rotas FastAPI (`routes_audits`, `routes_ncm_tools`, `routes_exports`).
* [ ] Escrever suíte `pytest` rigorosa em `backend/tests/`:
  1. `test_anexo1_math.py`: valida o cálculo exato da alíquota efetiva nas 6 faixas do Anexo I (incluindo $P_{\text{ICMS}} = 0\%$ na 6ª faixa acima do sublimite!).
  2. `test_ncm_catalog.py`: valida classificação correta de medicamentos, bebidas frias, cosméticos e autopeças, e comprova que itens de controle negativo (ex: enxaguatório bucal `33069000` ou arroz `10063021`) NÃO são marcados como monofásicos.
  3. `test_xml_zip_ingestor.py`: comprova expurgo automático de NFC-e acompanhada de evento de cancelamento `110111`, rejeição de CFOP de remessa/devolução, idempotência de chaves repetidas no mesmo `.zip` e bloqueio de XXE / Zip Bomb.
  4. `test_e2e_paywall_and_recovery.py`: cria auditoria via upload `.zip` -> verifica que `GET /api/public/audits/{token}` retorna totais corretos mas mascara os NCMs além das 2 amostras -> verifica que `/export-xlsx` e `/export-pdf` retornam `HTTP 402` antes do unlock -> chama `/unlock` -> comprova retorno `HTTP 200` com arquivo `.xlsx` contendo a aba `Quadro_Retificacao_PGDAS` (onde a soma dos 4 baldes bate centavo a centavo com a receita total!) e arquivo `.pdf` válido (`%PDF-`).
* [ ] Executar `pytest -v` e garantir **100% de aprovação**.

### Fase 3: Frontend Next.js Completo (Funil Cavalo de Troia + Ferramenta SEO NCM)

* [ ] Inicializar `frontend/` com Next.js 14+ App Router, TypeScript estrito, Tailwind CSS e `lucide-react`.
* [ ] Implementar `src/lib/formatters.ts` e `src/lib/api.ts` (`NEXT_PUBLIC_API_URL=http://localhost:8000`).
* [ ] Construir `/`, `/audits/[token]` e `/tools/ncm` com todos os componentes interativos.
* [ ] Rodar `npm run build` (e `tsc --noEmit`) garantindo **zero erros de compilação ou tipagem**.

### Fase 4: Orquestração Local & Smoke Test E2E

* [ ] Criar `Makefile` e `docker-compose.yml` na raiz para subir backend (`:8000`) e frontend (`:3000`) com um único comando.
* [ ] Subir o servidor FastAPI em background e validar via chamadas HTTP reais: `/api/health`, `/api/tools/ncm-search?q=cerveja`, `/api/audits/run-sample/drogaria`, bloqueio `402` antes do pagamento, desbloqueio via `/unlock` e integridade binária do `.xlsx` e `.pdf`.
* [ ] Gerar `README.md` claro documentando os 2 comandos para subir o sistema, a matemática exata da LC 123/2006 Anexo I implementada e como plugar um gateway real de Pix (AbacatePay / Asaas / Stripe) no endpoint `/unlock`.

---

## 8. Critérios de Aceite Final (Definition of Done)

O trabalho só estará concluído quando TODOS os itens abaixo forem verdadeiros:

1. `pytest` passa 100% dos testes matemáticos do Anexo I, tributários de NCM, forenses de ZIP/XML e de Paywall no `backend/`.
2. `npm run build` compila de primeira sem qualquer erro de TypeScript ou lint no `frontend/`.
3. Zero uso de `float` para valores monetários e zero vazamento de dados bloqueados no JSON antes do desbloqueio (`HTTP 402` ativo nos downloads).
4. Notas fiscais com evento de cancelamento `110111` no `.zip` e CFOPs não-comerciais são expurgados automaticamente sem contaminar o crédito tributário.
5. Na planilha `.xlsx` exportada após o desbloqueio, a soma dos 4 baldes de segregação do PGDAS-D fecha exatamente $100\%$ com o faturamento comercial auditado em cada competência.
6. O frontend preserva integralmente o **Design System Híbrido Sens Labs** (`AuthLayout.tsx` Dark Mode + `DashboardLayout.tsx` Light Mode, `tailwind.config.js` com tokens Sens Labs, geometria seca `rounded-md`/`rounded-sm`, tipografia `Space Grotesk` + `Inter` + `JetBrains Mono` e badges dessaturados, com zero `rounded-xl`, `rounded-2xl`, `rounded-full` ou regressão para estética Tailwind genérica).