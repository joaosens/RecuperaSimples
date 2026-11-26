# RecuperaSimples XML — Guia do Usuário, Comercial & Operação (Sens Labs)

## 🎯 Resumo do Escopo

O **RecuperaSimples XML** analisa automaticamente lotes de notas fiscais eletrônicas (**NF-e 55** e **NFC-e 65**) em `.ZIP` ou `.XML` para identificar **créditos de PIS/COFINS Monofásico e ICMS-ST** pagos a maior no Simples Nacional (Anexo I). Em poucos segundos, gera a **Planilha Oficial de Retificação PGDAS-D (`.XLSX`)** e o **Parecer Técnico White-Label (`.PDF`)** prontos para protocolar a restituição em conta corrente junto à Receita Federal.

---

## 👤 Perfil do Usuário

- **Para quem é:** Escritórios de Contabilidade, Consultorias Tributárias B2B e Empresas Varejistas/Atacadistas do **Simples Nacional — Anexo I (Comércio)**, especialmente **Farmácias e Drogarias, Autopeças e Pneus, Distribuidoras de Bebidas/Adegas, Minimercados, Perfumarias, Pet Shops e Revendas de Combustíveis/GLP**.
- **Qual dor resolve:** Contribuintes do Simples Nacional frequentemente lançam 100% do faturamento como receita normal no PGDAS-D — pagando em duplicidade tributos que a indústria já recolheu na fonte (Monofásico e Substituição Tributária). Cruzar centenas de XMLs manualmente item a item por NCM/CFOP/CSOSN, expurgar notas canceladas e recalcular faixas da LC 123/2006 com atualização SELIC leva dias no Excel e gera alto risco de erro fiscal. O RecuperaSimples XML automatiza 100% dessa auditoria em memória com cálculo determinístico em centavos inteiros.

---

## 🚀 Passo a Passo de Uso

### 1. Acesso à Carteira Contábil (Opcional para Diagnóstico, Recomendado para Escritórios)
- Acesse `/login` (ou clique em **Entrar / Criar Conta** no cabeçalho) para registrar seu escritório contábil, salvar seu histórico isolado de CNPJs e configurar o cabeçalho **White-Label** (Nome e CNPJ da contabilidade) nos pareceres PDF.
- **Atalho de Avaliação:** Em ambiente local/demonstração, utilize o botão **"Acesso Rápido: Entrar com Escritório Contábil Demo (1 Clique)"** para explorar uma carteira já populada.

### 2. Envio do Lote XML e Enquadramento no Anexo I
1. Na tela inicial (`/`), informe a **Razão Social** e o **CNPJ** (14 dígitos) da empresa auditada.
2. Digite a **Receita Bruta Acumulada em 12 Meses (`RBT12`)** ou clique nos atalhos rápidos de faixa. O painel lateral exibe imediatamente a **Faixa do Anexo I**, a **Alíquota Efetiva** e as **Repartições exatas de PIS, COFINS e ICMS**.
3. Marque as caixas apenas se o cliente **já segregava** PIS/COFINS Monofásico ou ICMS-ST no PGDAS-D (para evitar dupla contagem).
4. Arraste o arquivo `.ZIP` (ou múltiplos `.XML`s) para a área de upload e clique em **"Auditar Lote XML e Calcular Crédito Gratuitamente"**.
   - *Sem XML no momento?* Clique em um dos **3 lotes reais de demonstração** (**Drogaria**, **Autopeças** ou **Bebidas**) logo abaixo do formulário ou execute a simulação interativa para testar todo o fluxo em 1 clique.

### 3. Conferência Gratuita do Diagnóstico (`/audits/[token]`)
- O sistema exibe o **Total Líquido Atualizado a Recuperar (Principal + SELIC)**, o detalhamento por tributo, o total de notas válidas e quantas notas canceladas (Evento `110111`) foram expurgadas automaticamente.
- Na tabela **"Prova Matemática Aberta"**, os **2 primeiros grupos de NCM** ficam 100% abertos com vendas auditadas, base legal federal e crédito apurado para você conferir na calculadora antes de pagar qualquer valor.

### 4. Liberação e Download do Dossiê Completo
- Após o pagamento, a tela é liberada automaticamente:
  1. **Personalize o White-Label (opcional):** Informe o Nome e CNPJ do escritório para estampar o cabeçalho e rodapé do parecer.
  2. **Baixe a Planilha PGDAS-D (`.XLSX`):** Contém 3 abas completas (`Quadro_Retificacao_PGDAS` com os 4 baldes oficiais que fecham 100% com o faturamento mensal, `Memoria_Por_NCM` e `Auditoria_Chave_a_Chave` com as chaves SEFAZ de 44 dígitos).
  3. **Baixe o Parecer Técnico (`.PDF`):** Documento executivo com memória matemática da alíquota efetiva, citação legal expressa (Leis nº 10.147/2000, 10.485/2002, 13.097/2015 e LC 123/2006) e roteiro operacional para pedido de restituição no e-CAC.

---

## 💳 Fluxo de Pagamento (Mercado Pago)

O RecuperaSimples XML opera no modelo **Diagnóstico Gratuito + Paywall Server-Side (`HTTP 402`)**: você vê o valor exato recuperável antes de investir, e os dados completos e downloads só são transmitidos após a quitação.

1. **Preço Transparente:** O card de desbloqueio exibe lado a lado a **Taxa Única do Dossiê** e o **Retorno Auditado (R$ a recuperar)** do lote analisado.
2. **Pix Transparente (Mercado Pago):**
   - Informe opcionalmente o e-mail para comprovante e clique em **"Gerar QR Code Pix Instantâneo (Mercado Pago)"**.
   - Escaneie o **QR Code** no aplicativo do seu banco ou clique em **"Copiar Pix Copia e Cola"**.
   - A página verifica a compensação automaticamente a cada 4 segundos via Webhook assinado (`HMAC-SHA256`), liberando o dossiê e os downloads na hora. *(Em ambiente local `localhost`, há também o botão auxiliar de simulação de confirmação Pix para testes de QA).*
3. **Cartão de Crédito em até 12x (Mercado Pago Checkout Pro):**
   - Clique em **"Pagar com Cartão de Crédito em até 12x (Checkout Pro)"** para ser redirecionado ao ambiente seguro do Mercado Pago. Assim que aprovado, você retorna automaticamente à auditoria já desbloqueada.

---

## 💡 Dicas de Otimização

- **Inclua os XMLs de Cancelamento (`110111`) no mesmo `.ZIP`:** Nunca separe manualmente antes de subir. O motor detecta eventos de cancelamento, notas denegadas (`301`) e inutilizações, além de ignorar CFOPs não comerciais (`5152`, `5202`, `5910`) e duplicidades de chave de 44 dígitos.
- **Atenção ao Sublimite Estadual (6ª Faixa — acima de R$ 3,6M):** Quando a `RBT12` ultrapassa R$ 3.600.000,00, o ICMS já é recolhido fora do DAS. O sistema zera automaticamente a repartição de ICMS-ST no cálculo para impedir falsos positivos em fiscalizações.
- **Use a Consulta NCM Gratuita (`/tools/ncm`) na Prospecção:** Antes de fechar contrato com um cliente, pesquise produtos por nome ou código NCM (ex.: `dipirona`, `cerveja`, `pneu`, `33069000`) para demonstrar em segundos itens monofásicos e controles negativos que não têm benefício.
- **Retificação dos últimos 60 meses:** A legislação permite retificar competências dos últimos 5 anos no PGDAS-D e solicitar restituição em conta corrente via Pedido Eletrônico de Restituição no Portal do Simples Nacional / e-CAC.

---

## ⚙️ Referência Técnica Rápida (Ambiente Local & QA)

```powershell
# 1. Backend (FastAPI + SQLite offline-ready na porta :8000)
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000

# 2. Frontend (Next.js 14 App Router na porta :3000)
cd frontend
npm run dev
```

Para executar a suíte de testes automatizados (`pytest`):

```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```
