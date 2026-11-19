"""Base determinística de regras NCM para PIS/COFINS Monofásico (Simples Nacional)."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class MonofasicoRule:
    """Regra legal determinística de tributação monofásica de PIS/COFINS."""

    ncm_prefix: str
    match_type: Literal["EXACT", "PREFIX"]
    excluded_ncms: tuple[str, ...]
    sector: str
    sector_label: str
    description: str
    legal_basis: str
    notes: str
    keywords: str


@dataclass(frozen=True)
class NormalTaxReferenceItem:
    """Item de controle negativo / tributação normal para consulta educativa NCM."""

    ncm_code: str
    sector: str
    sector_label: str
    description: str
    legal_basis: str
    notes: str
    keywords: str


@dataclass(frozen=True)
class NcmClassificationResult:
    """Resultado determinístico da classificação de um código NCM."""

    ncm_code: str
    formatted_ncm: str
    is_monofasico: bool
    sector: str
    sector_label: str
    description: str
    legal_basis: str
    notes: str
    matched_rule_prefix: str | None


@dataclass(frozen=True)
class NcmSearchItem:
    """Registro de busca para a micro-ferramenta gratuita de consulta NCM."""

    ncm_code: str
    formatted_ncm: str
    is_monofasico: bool
    status_label: str
    sector: str
    sector_label: str
    description: str
    legal_basis: str
    notes: str


# Catálogo com 70+ regras reais agrupadas nos 5 setores campeões de recuperação no Anexo I.
MONOFASICO_RULES: tuple[MonofasicoRule, ...] = (
    # =========================================================================
    # 1. BEBIDAS FRIAS — Lei nº 13.097/2015 (arts. 14 a 36)
    # =========================================================================
    MonofasicoRule(
        ncm_prefix="22011000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="BEBIDAS_FRIAS",
        sector_label="Bebidas Frias",
        description="Águas minerais e águas gaseificadas (naturais ou artificiais)",
        legal_basis="Lei nº 13.097/2015, art. 14, I c/c art. 25",
        notes="Tributação concentrada na indústria/importador. Alíquota zero de PIS/COFINS no varejo/atacado.",
        keywords="agua mineral agua gaseificada garrafa fardo bebida fria",
    ),
    MonofasicoRule(
        ncm_prefix="22021000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="BEBIDAS_FRIAS",
        sector_label="Bebidas Frias",
        description="Refrigerantes, refrescos e águas aromatizadas ou adicionadas de açúcar",
        legal_basis="Lei nº 13.097/2015, art. 14, II c/c art. 25",
        notes="Inclui refrigerantes PET, lata e águas saborizadas/tonicas.",
        keywords="refrigerante guarana coca cola soda refresco agua saborizada tonica",
    ),
    MonofasicoRule(
        ncm_prefix="22029100",
        match_type="EXACT",
        excluded_ncms=(),
        sector="BEBIDAS_FRIAS",
        sector_label="Bebidas Frias",
        description="Cervejas sem álcool",
        legal_basis="Lei nº 13.097/2015, art. 14, IV c/c art. 25",
        notes="Cerveja sem álcool enquadrada no regime de bebidas frias (Ex 2202.91.00).",
        keywords="cerveja sem alcool zero alcool malte",
    ),
    MonofasicoRule(
        ncm_prefix="22029900",
        match_type="EXACT",
        excluded_ncms=(),
        sector="BEBIDAS_FRIAS",
        sector_label="Bebidas Frias",
        description="Bebidas energéticas, isotônicos e chás prontos para consumo (Ex 01/03)",
        legal_basis="Lei nº 13.097/2015, art. 14, III e IV c/c art. 25",
        notes="Abrange energéticos, isotônicos e compostos líquidos prontos (observar Ex TIPI quando aplicável).",
        keywords="energetico red bull monster isotonico gatorade cha pronto",
    ),
    MonofasicoRule(
        ncm_prefix="22030000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="BEBIDAS_FRIAS",
        sector_label="Bebidas Frias",
        description="Cervejas de malte e chope (lata, garrafa, barril)",
        legal_basis="Lei nº 13.097/2015, art. 14, IV c/c art. 25",
        notes="Cervejas pilsen, IPA, puro malte e chope em qualquer embalagem.",
        keywords="cerveja chope chopp pilsen puro malte ipa heineken brahma skol",
    ),
    MonofasicoRule(
        ncm_prefix="21069010",
        match_type="EXACT",
        excluded_ncms=(),
        sector="BEBIDAS_FRIAS",
        sector_label="Bebidas Frias",
        description="Preparações compostas para elaboração de bebidas (xaropes/concentrados)",
        legal_basis="Lei nº 13.097/2015, art. 14, V c/c art. 25",
        notes="Preparações líquidas ou em pó destinadas ao preparo de bebidas frias (Ex 02).",
        keywords="xarope preparado liquido bebida concentrado post mix",
    ),
    # =========================================================================
    # 2. FARMÁCIA E MEDICAMENTOS — Lei nº 10.147/2000 (art. 1º, I, "a")
    # =========================================================================
    MonofasicoRule(
        ncm_prefix="30012090",
        match_type="EXACT",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Outros extratos de glândulas ou outros órgãos para usos opoterápicos",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Produto farmacêutico listado expressamente no art. 1º da Lei nº 10.147/2000.",
        keywords="extrato glandula opoterapico farmacia",
    ),
    MonofasicoRule(
        ncm_prefix="30019010",
        match_type="EXACT",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Heparina e seus sais",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Anticoagulante farmacêutico sob tributação monofásica.",
        keywords="heparina anticoagulante medicamento",
    ),
    MonofasicoRule(
        ncm_prefix="30019090",
        match_type="EXACT",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Outras substâncias humanas ou animais preparadas para fins terapêuticos",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Produtos da posição 3001.90.90 sujeitos à alíquota zero no varejo.",
        keywords="substancia terapeutica farmaceutico",
    ),
    MonofasicoRule(
        ncm_prefix="300310",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Medicamentos contendo penicilinas ou derivados (não acondicionados em doses)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Posição 3003 integralmente monofásica quando classificada na lista positiva/negativa da Lei 10.147/2000.",
        keywords="penicilina antibiotico medicamento 3003",
    ),
    MonofasicoRule(
        ncm_prefix="300320",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Medicamentos contendo outros antibióticos (não em doses)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Antibióticos da subposição 3003.20.",
        keywords="antibiotico medicamento 3003",
    ),
    MonofasicoRule(
        ncm_prefix="300331",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Medicamentos contendo insulina (não acondicionados em doses)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Insulinas e preparados para diabetes.",
        keywords="insulina diabetes medicamento 3003",
    ),
    MonofasicoRule(
        ncm_prefix="300339",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Medicamentos contendo hormônios ou esteroides (não em doses)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Subposição 3003.39 contemplada na Lei 10.147/2000.",
        keywords="hormonio medicamento farmacia 3003",
    ),
    MonofasicoRule(
        ncm_prefix="300341",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Medicamentos contendo efedrina ou seus sais (não em doses)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Subposição 3003.41.",
        keywords="efedrina medicamento 3003",
    ),
    MonofasicoRule(
        ncm_prefix="300349",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Medicamentos contendo outros alcaloides ou derivados (não em doses)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Subposição 3003.49.",
        keywords="alcaloide medicamento 3003",
    ),
    MonofasicoRule(
        ncm_prefix="300390",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Outros medicamentos para fins terapêuticos ou profiláticos (não em doses)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Inclui formulações e manipulados industriais da subposição 3003.90.",
        keywords="medicamento generico farmaceutico 3003",
    ),
    MonofasicoRule(
        ncm_prefix="300410",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Medicamentos em doses contendo penicilinas ou estreptomicinas",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Amoxicilina, ampicilina e antibióticos penicilínicos em embalagem para venda a varejo.",
        keywords="amoxicilina penicilina antibiotico medicamento 3004",
    ),
    MonofasicoRule(
        ncm_prefix="300420",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Medicamentos em doses contendo outros antibióticos (azitromicina, cefalexina, etc.)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Principal grupo de antibióticos de balcão de drogaria.",
        keywords="azitromicina cefalexina ciprofloxacino antibiotico medicamento 3004",
    ),
    MonofasicoRule(
        ncm_prefix="300431",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Medicamentos em doses contendo insulina",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Canetas e frascos de insulina humana e análoga.",
        keywords="insulina caneta diabetes medicamento 3004",
    ),
    MonofasicoRule(
        ncm_prefix="300432",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Medicamentos em doses contendo hormônios corticosteroides",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Prednisona, dexametasona, hidrocortisona e similares.",
        keywords="prednisona dexametasona corticoide medicamento 3004",
    ),
    MonofasicoRule(
        ncm_prefix="300439",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Medicamentos em doses contendo outros hormônios (levotiroxina, etc.)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Hormônios tireoidianos e similares em doses.",
        keywords="levotiroxina puran t4 hormonio medicamento 3004",
    ),
    MonofasicoRule(
        ncm_prefix="300441",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Medicamentos em doses contendo efedrina ou seus sais",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Subposição 3004.41 para venda a retalho.",
        keywords="efedrina descongestionante medicamento 3004",
    ),
    MonofasicoRule(
        ncm_prefix="300449",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Medicamentos em doses contendo outros alcaloides",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Inclui escopolamina (Buscopan) e derivados.",
        keywords="escopolamina buscopan alcaloide medicamento 3004",
    ),
    MonofasicoRule(
        ncm_prefix="300450",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Medicamentos em doses contendo vitaminas ou suplementos medicamentosos",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Atenção: vale para medicamentos registrados na posição 3004.50 (não confundir com alimentos 2106.90.30).",
        keywords="vitamina d complexo b medicamento 3004",
    ),
    MonofasicoRule(
        ncm_prefix="300460",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Medicamentos em doses contendo antimaláricos",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Subposição 3004.60.",
        keywords="antimalarico medicamento 3004",
    ),
    MonofasicoRule(
        ncm_prefix="300490",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Outros medicamentos em doses (dipirona, paracetamol, losartana, omeprazol, etc.)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Maior NCM em volume de vendas nas drogarias do Simples Nacional.",
        keywords="dipirona paracetamol ibuprofeno losartana omeprazol dorflex neosaldina medicamento remedio",
    ),
    MonofasicoRule(
        ncm_prefix="30066000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="FARMACIA_MEDICAMENTOS",
        sector_label="Farmácia e Medicamentos",
        description="Preparações químicas contraceptivas à base de hormônios ou espermicidas",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'a' e art. 2º",
        notes="Anticoncepcionais expressamente previstos na lista monofásica.",
        keywords="anticoncepcional contraceptivo pilula farmacia",
    ),
    # =========================================================================
    # 3. PERFUMARIA, COSMÉTICOS E HIGIENE — Lei nº 10.147/2000 (art. 1º, I, "b")
    # =========================================================================
    MonofasicoRule(
        ncm_prefix="33030010",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Perfumes (extratos)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Posição 33.03 integralmente monofásica para PIS/COFINS.",
        keywords="perfume extrato fragrancia cosmetico",
    ),
    MonofasicoRule(
        ncm_prefix="33030020",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Águas-de-colônia e deo-colônias",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Inclui colônias infantis e adultas.",
        keywords="agua de colonia deo colonia lavanda perfume",
    ),
    MonofasicoRule(
        ncm_prefix="33041000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Produtos de maquiagem para os lábios (batom, gloss, protetor labial)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Posição 33.04 integralmente monofásica.",
        keywords="batom gloss protetor labial maquiagem",
    ),
    MonofasicoRule(
        ncm_prefix="33042010",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Sombra, delineador, lápis para sobrancelhas e rímel",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Maquiagem para os olhos.",
        keywords="rimel mascara cilios delineador sombra lapis olho maquiagem",
    ),
    MonofasicoRule(
        ncm_prefix="33042090",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Outros produtos de maquiagem para os olhos",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Demais itens de maquiagem ocular.",
        keywords="maquiagem olhos primer",
    ),
    MonofasicoRule(
        ncm_prefix="33043000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Preparações para manicuros e pedicuros (esmaltes, removedores, bases)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Esmaltes e acetonas preparadas de beleza.",
        keywords="esmalte base unha manicure acetona removedor",
    ),
    MonofasicoRule(
        ncm_prefix="33049100",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Pós faciais e corporais, incluindo os compactos e talcos",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Inclui pó compacto, blush em pó e talco perfumado.",
        keywords="po compacto blush talco maquiagem",
    ),
    MonofasicoRule(
        ncm_prefix="33049910",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Cremes de beleza, cremes nutritivos e loções tônicas para pele",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Hidratantes faciais, anti-idade e água micelar cosmética.",
        keywords="creme hidratante locao tonica rosto anti idade dermocosmetico",
    ),
    MonofasicoRule(
        ncm_prefix="33049990",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Protetores solares, bronzeadores, hidratantes corporais e bases líquidas",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Altíssima incidência em farmácias e perfumarias.",
        keywords="protetor solar bloqueador fps bronzeador base liquida hidratante",
    ),
    MonofasicoRule(
        ncm_prefix="33051000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Xampus (shampoos) para os cabelos",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Posição 33.05 integralmente sujeita ao regime monofásico.",
        keywords="xampu shampoo cabelo anticaspa",
    ),
    MonofasicoRule(
        ncm_prefix="33052000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Preparações para ondulação ou alisamento permanentes dos cabelos",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Produtos capilares da subposição 3305.20.00.",
        keywords="alisante capilar progressiva permanente cabelo",
    ),
    MonofasicoRule(
        ncm_prefix="33053000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Laquês e fixadores para o cabelo",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Sprays fixadores e mousses capilares.",
        keywords="laque spray fixador cabelo mousse",
    ),
    MonofasicoRule(
        ncm_prefix="33059000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Condicionadores, máscaras capilares, tinturas e cremes de pentear",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Inclui tinturas capilares e máscaras de tratamento.",
        keywords="condicionador creme pentear mascara capilar tintura cabelo",
    ),
    MonofasicoRule(
        ncm_prefix="33061000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Dentifrícios (cremes e géis dentais)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Atenção: apenas 3306.10.00 e 3306.20.00 são monofásicos. Enxaguatórios (3306.90.00) NÃO entram!",
        keywords="creme dental pasta de dente gel dental colgate sensodyne",
    ),
    MonofasicoRule(
        ncm_prefix="33062000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Fios e fitas utilizados para limpar os espaços interdentais (fio dental)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Fio dental e fita dental expressamente incluídos na Lei 10.147/2000.",
        keywords="fio dental fita dental higiene bucal",
    ),
    MonofasicoRule(
        ncm_prefix="33071000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Preparações para barbear (espumas, géis e loções pós-barba)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Exclui apenas aparelhos/lâminas metálicas de barbear (8212).",
        keywords="espuma barbear gel barbear pos barba after shave",
    ),
    MonofasicoRule(
        ncm_prefix="33072010",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Desodorantes corporais e antiperspirantes líquidos (aerosol, spray)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Desodorantes aerosol e spray.",
        keywords="desodorante aerosol spray antitranspirante rexona dove",
    ),
    MonofasicoRule(
        ncm_prefix="33072090",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Outros desodorantes corporais e antiperspirantes (roll-on, creme, bastão)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Desodorantes roll-on, stick e em creme.",
        keywords="desodorante roll on creme bastao antiperspirante",
    ),
    MonofasicoRule(
        ncm_prefix="33073000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Sais perfumados e outras preparações para banhos",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Inclui espumas e sais de banho da posição 3307.30.00.",
        keywords="sais de banho espuma banho",
    ),
    MonofasicoRule(
        ncm_prefix="34011190",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Sabões de toucador (sabonetes em barra medicinais/comuns)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' (Ex 01 — sabões de toucador)",
        notes="Sabonetes sólidos de toucador listados expressamente no art. 1º, I, 'b' da Lei 10.147/2000.",
        keywords="sabonete barra sabao toucador dove lux protex",
    ),
    MonofasicoRule(
        ncm_prefix="96032100",
        match_type="EXACT",
        excluded_ncms=(),
        sector="PERFUMARIA_HIGIENE",
        sector_label="Perfumaria, Cosméticos e Higiene Pessoal",
        description="Escovas de dentes, incluindo as escovas para dentaduras",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' e art. 2º",
        notes="Escovas dentais incluídas expressamente na Lei nº 10.147/2000.",
        keywords="escova de dente dental oral b colgate",
    ),
    # =========================================================================
    # 4. AUTOPEÇAS, PNEUS, CÂMARAS E BATERIAS — Lei nº 10.485/2002
    # =========================================================================
    MonofasicoRule(
        ncm_prefix="40111000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Pneumáticos novos de borracha para automóveis de passageiros",
        legal_basis="Lei nº 10.485/2002, art. 5º",
        notes="Pneus novos de passeio e SUVs leves com tributação concentrada no fabricante/importador.",
        keywords="pneu carro automovel aro 14 15 16 17 pirelli michelin",
    ),
    MonofasicoRule(
        ncm_prefix="40112010",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Pneumáticos novos para ônibus ou caminhões (medida 11.00-24)",
        legal_basis="Lei nº 10.485/2002, art. 5º",
        notes="Pneus de linha pesada.",
        keywords="pneu caminhao onibus carga",
    ),
    MonofasicoRule(
        ncm_prefix="40112090",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Outros pneumáticos novos para ônibus, caminhões ou utilitários",
        legal_basis="Lei nº 10.485/2002, art. 5º",
        notes="Pneus de carga e utilitários leves (vans/picapes).",
        keywords="pneu utilitario caminhao van pickup",
    ),
    MonofasicoRule(
        ncm_prefix="40114000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Pneumáticos novos de borracha para motocicletas",
        legal_basis="Lei nº 10.485/2002, art. 5º",
        notes="Pneus novos para motos e motonetas.",
        keywords="pneu moto motocicleta motopecas",
    ),
    MonofasicoRule(
        ncm_prefix="40131010",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Câmaras-de-ar de borracha para ônibus ou caminhões",
        legal_basis="Lei nº 10.485/2002, art. 5º",
        notes="Câmaras-de-ar linha pesada.",
        keywords="camara de ar caminhao onibus",
    ),
    MonofasicoRule(
        ncm_prefix="40131090",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Câmaras-de-ar de borracha para automóveis de passageiros",
        legal_basis="Lei nº 10.485/2002, art. 5º",
        notes="Câmaras-de-ar automotivas.",
        keywords="camara de ar carro automovel",
    ),
    MonofasicoRule(
        ncm_prefix="40139000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Outras câmaras-de-ar de borracha (inclusive motocicletas)",
        legal_basis="Lei nº 10.485/2002, art. 5º",
        notes="Câmaras-de-ar para motocicletas e implementos.",
        keywords="camara de ar moto motocicleta",
    ),
    MonofasicoRule(
        ncm_prefix="840991",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Partes reconhecíveis de motores de ignição por centelha (pistões, cabeçotes, válvulas)",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Componentes internos de motores a gasolina/flex.",
        keywords="pistao anel cabecote valvula motor autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="840999",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Partes reconhecíveis de motores diesel (bicos injetores, bronzinas, camisas)",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Componentes de motores diesel.",
        keywords="motor diesel bico injetor bronzina autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="84133010",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Bombas de combustível para motores de ignição por centelha ou compressão",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Bombas elétricas e mecânicas de combustível.",
        keywords="bomba de combustivel gasolina alcool diesel autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="84133020",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Bombas de óleo lubrificante para motores",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Bombas de óleo automotivas.",
        keywords="bomba de oleo motor autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="84133030",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Bombas de água para arrefecimento de motores",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Bombas d'água de arrefecimento.",
        keywords="bomba de agua arrefecimento radiador autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="84133090",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Outras bombas para líquidos em motores de veículos",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Subposição 8413.30.90 constante do Anexo I da Lei 10.485/2002.",
        keywords="bomba injetora motor autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="84212300",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Filtros de óleo ou de combustível para motores",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Filtros de óleo e filtros de combustível automotivos.",
        keywords="filtro de oleo filtro combustivel tecfil fram mann autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="84213100",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Filtros de entrada de ar para motores de ignição ou diesel",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Filtros de ar de motor.",
        keywords="filtro de ar motor autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="85071010",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Acumuladores elétricos (baterias automotivas) até 20 Ah",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Baterias de chumbo-ácido para motos e pequenos veículos.",
        keywords="bateria moto acumulador chumbo moura heliar",
    ),
    MonofasicoRule(
        ncm_prefix="85071090",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Acumuladores elétricos (baterias automotivas) de 45Ah, 60Ah, 70Ah, 100Ah, 150Ah",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Baterias automotivas de arranque para carros e caminhões.",
        keywords="bateria carro automotiva 60ah moura heliar acdelco autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="85111000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Velas de ignição para motores",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Velas de ignição NGK, Bosch, etc.",
        keywords="vela ignicao ngk bosch motor autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="851120",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Magnetos, dínamos-magnetos e volantes magnéticos",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Componentes de ignição da subposição 8511.20.",
        keywords="magneto estator ignicao moto autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="851130",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Distribuidores e bobinas de ignição",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Bobinas e módulos distribuidores.",
        keywords="bobina ignicao distribuidor autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="85114000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Motores de arranque, mesmo funcionando como geradores",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Motores de partida automotivos.",
        keywords="motor de arranque partida autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="85115010",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Alternadores para veículos automóveis",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Alternadores completos.",
        keywords="alternador gerador eletrico autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="851220",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Aparelhos de iluminação ou de sinalização visual para automóveis (faróis, lanternas)",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Faróis e lanternas automotivas.",
        keywords="farol lanterna seta iluminacao autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="87081000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Para-choques e suas partes para veículos automóveis",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Posição 87.08 quase integralmente coberta pelos Anexos I e II da Lei 10.485/2002.",
        keywords="parachoque para-choque lataria autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="870829",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Outras partes e acessórios de carroçarias (para-lamas, capôs, portas, grades)",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Partes de carroceria automotiva.",
        keywords="capo paralama porta carroceria grade autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="870830",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Freios, servo-freios, pastilhas, lonas e discos de freio",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Inclui pastilhas de freio (8708.30.19), discos, tambores e cilindros.",
        keywords="pastilha de freio disco freio lona tambor freio cobreq frasle autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="870840",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Caixas de marchas (câmbio) e suas partes",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Componentes de câmbio manual e automático.",
        keywords="cambio caixa de marcha engrenagem autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="870850",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Eixos motores com diferencial, eixos não motores e suas partes (homocinéticas)",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Inclui juntas homocinéticas, semieixos e diferenciais.",
        keywords="homocinetica semieixo diferencial eixo autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="870870",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Rodas, suas partes e acessórios (cubos de roda)",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Rodas de aço/liga leve e cubos.",
        keywords="roda cubo de roda calota autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="87088000",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Sistemas de suspensão e suas partes (amortecedores)",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Amortecedores, bandejas, pivôs e batentes de suspensão.",
        keywords="amortecedor suspensao bandeja pivo coxim cofap monroe autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="87089100",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Radiadores e suas partes para veículos automóveis",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Radiadores de água e trocadores de calor.",
        keywords="radiador arrefecimento colmeia autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="87089200",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Silenciosos e tubos de escape, e suas partes",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Escapamentos, abafadores e ponteiras.",
        keywords="escapamento silencioso abafador tubo escape autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="87089300",
        match_type="EXACT",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Embreagens e suas partes (platô, disco, atuador)",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Kits de embreagem completos e componentes.",
        keywords="kit embreagem plato disco atuador luk sachs autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="870894",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Volantes, barras e caixas de direção, e suas partes (terminais, axiais)",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Caixas de direção, terminais e barras axiais.",
        keywords="caixa direcao terminal direcao axial volante autopecas",
    ),
    MonofasicoRule(
        ncm_prefix="870899",
        match_type="PREFIX",
        excluded_ncms=(),
        sector="AUTOPECAS_PNEUS",
        sector_label="Autopeças, Pneus e Baterias",
        description="Outras partes e acessórios de veículos automóveis (bieletas, coxins, cabos)",
        legal_basis="Lei nº 10.485/2002, art. 3º e Anexo I",
        notes="Abrange diversos componentes de reposição da posição 8708.99.",
        keywords="bieleta coxim reservatorio cabo embreagem autopecas",
    ),
    # =========================================================================
    # 5. COMBUSTÍVEIS E GLP — Lei nº 9.718/1998 e Lei nº 11.116/2005
    # =========================================================================
    MonofasicoRule(
        ncm_prefix="27101259",
        match_type="EXACT",
        excluded_ncms=(),
        sector="COMBUSTIVEIS_GLP",
        sector_label="Combustíveis e GLP",
        description="Gasolina automotiva (comum e aditivada)",
        legal_basis="Lei nº 9.718/1998, art. 4º, I",
        notes="Incidência concentrada nas refinarias e importadores; revenda varejista tem alíquota zero no PIS/COFINS.",
        keywords="gasolina comum aditivada posto combustivel",
    ),
    MonofasicoRule(
        ncm_prefix="27101921",
        match_type="EXACT",
        excluded_ncms=(),
        sector="COMBUSTIVEIS_GLP",
        sector_label="Combustíveis e GLP",
        description="Óleo diesel (S10 e S500)",
        legal_basis="Lei nº 9.718/1998, art. 4º, II",
        notes="Óleo diesel rodoviário com tributação monofásica concentrada.",
        keywords="oleo diesel s10 s500 posto combustivel",
    ),
    MonofasicoRule(
        ncm_prefix="27111910",
        match_type="EXACT",
        excluded_ncms=(),
        sector="COMBUSTIVEIS_GLP",
        sector_label="Combustíveis e GLP",
        description="Gás Liquefeito de Petróleo — GLP (botijão P13, P20, P45)",
        legal_basis="Lei nº 9.718/1998, art. 4º, III",
        notes="Revenda de gás de cozinha GLP sujeita à alíquota zero de PIS/COFINS no PGDAS-D.",
        keywords="gas cozinha glp botijao p13 p45 distribuidora gas",
    ),
    MonofasicoRule(
        ncm_prefix="22071090",
        match_type="EXACT",
        excluded_ncms=(),
        sector="COMBUSTIVEIS_GLP",
        sector_label="Combustíveis e GLP",
        description="Álcool etílico hidratado carburante (etanol combustível)",
        legal_basis="Lei nº 9.718/1998, art. 5º e Decreto nº 6.573/2008",
        notes="Distribuidor e varejista (posto revendedor) têm alíquota zero de PIS/COFINS no etanol.",
        keywords="etanol alcool hidratado combustivel posto",
    ),
    MonofasicoRule(
        ncm_prefix="22071010",
        match_type="EXACT",
        excluded_ncms=(),
        sector="COMBUSTIVEIS_GLP",
        sector_label="Combustíveis e GLP",
        description="Álcool etílico anidro carburante",
        legal_basis="Lei nº 9.718/1998, art. 5º",
        notes="Álcool etílico para fins carburantes.",
        keywords="etanol anidro alcool combustivel",
    ),
)

# Itens de controle negativo (tributados normalmente para PIS/COFINS) que aparecem com frequência
# em drogarias, mercados, distribuidoras de bebidas e autopeças.
NORMAL_TAX_REFERENCE_ITEMS: tuple[NormalTaxReferenceItem, ...] = (
    NormalTaxReferenceItem(
        ncm_code="33069000",
        sector="TRIBUTACAO_NORMAL",
        sector_label="Tributação Normal (Não Monofásico)",
        description="Enxaguatórios bucais e antissépticos orais (Listerine, Plax, etc.)",
        legal_basis="Lei nº 10.147/2000, art. 1º, I, 'b' (exceção da subposição 3306.90)",
        notes="A Lei 10.147/2000 inclui apenas 3306.10 (dentifrícios) e 3306.20 (fios dentais). Enxaguatório bucal 3306.90.00 sofre tributação NORMAL de PIS/COFINS.",
        keywords="enxaguatorio bucal antisseptico listerine plax oral 33069000",
    ),
    NormalTaxReferenceItem(
        ncm_code="21069030",
        sector="TRIBUTACAO_NORMAL",
        sector_label="Tributação Normal (Não Monofásico)",
        description="Suplementos alimentares, polivitamínicos alimentícios e whey protein",
        legal_basis="LC 123/2006 — Anexo I (tributação integral de PIS/COFINS)",
        notes="Suplemento alimentar registrado na posição 21.06 não é medicamento (30.04). Não segregar como monofásico.",
        keywords="suplemento alimentar polivitaminico whey creatina colageno 21069030",
    ),
    NormalTaxReferenceItem(
        ncm_code="10063021",
        sector="TRIBUTACAO_NORMAL",
        sector_label="Tributação Normal (Não Monofásico)",
        description="Arroz semibranqueado ou branqueado, polido ou brunido",
        legal_basis="Lei nº 10.925/2004 (alíquota zero apenas no Lucro Real/Presumido, NÃO no Simples)",
        notes="Alíquota zero da cesta básica (Lei 10.925/2004) NÃO se aplica às empresas optantes pelo Simples Nacional.",
        keywords="arroz alimento cesta basica mercado 10063021",
    ),
    NormalTaxReferenceItem(
        ncm_code="44029000",
        sector="TRIBUTACAO_NORMAL",
        sector_label="Tributação Normal (Não Monofásico)",
        description="Carvão vegetal para churrasco",
        legal_basis="LC 123/2006 — Anexo I (tributação normal de PIS/COFINS)",
        notes="Item de conveniência/adega sem incidência monofásica federal.",
        keywords="carvao vegetal churrasco adega bebidas",
    ),
    NormalTaxReferenceItem(
        ncm_code="22019000",
        sector="TRIBUTACAO_NORMAL",
        sector_label="Tributação Normal (Não Monofásico)",
        description="Gelo comum e neve (não água mineral/gaseificada)",
        legal_basis="Lei nº 13.097/2015, art. 14 (não abrange subposição 2201.90)",
        notes="Diferente da água mineral (2201.10.00), gelo comum em pacote (2201.90.00) NÃO é monofásico.",
        keywords="gelo cubo pacote gelo comum bebidas",
    ),
    NormalTaxReferenceItem(
        ncm_code="27101932",
        sector="TRIBUTACAO_NORMAL",
        sector_label="Tributação Normal PIS/COFINS (Sujeito a ICMS-ST)",
        description="Óleos lubrificantes automotivos com aditivos",
        legal_basis="LC 123/2006 — Anexo I (PIS/COFINS normal; verificar ICMS-ST via CFOP 5405/CSOSN 500)",
        notes="Óleo lubrificante NÃO possui monofasia de PIS/COFINS para o varejista, mas normalmente possui ICMS-ST retido.",
        keywords="oleo lubrificante motor 5w30 15w40 autopecas",
    ),
    NormalTaxReferenceItem(
        ncm_code="38200000",
        sector="TRIBUTACAO_NORMAL",
        sector_label="Tributação Normal (Não Monofásico)",
        description="Preparações anticongelantes e fluidos para radiadores",
        legal_basis="LC 123/2006 — Anexo I (tributação normal)",
        notes="Aditivo de radiador fora dos anexos da Lei 10.485/2002.",
        keywords="fluido aditivo radiador anticongelante autopecas",
    ),
    NormalTaxReferenceItem(
        ncm_code="19059090",
        sector="TRIBUTACAO_NORMAL",
        sector_label="Tributação Normal (Não Monofásico)",
        description="Salgadinhos, amendoins preparados e petiscos",
        legal_basis="LC 123/2006 — Anexo I (tributação normal de PIS/COFINS)",
        notes="Item alimentar de conveniência sem monofasia de PIS/COFINS.",
        keywords="petisco salgadinho biscoito amendoim bebidas",
    ),
)

_EXACT_RULES: dict[str, MonofasicoRule] = {
    rule.ncm_prefix: rule for rule in MONOFASICO_RULES if rule.match_type == "EXACT"
}
_PREFIX_RULES: tuple[MonofasicoRule, ...] = tuple(
    sorted(
        (rule for rule in MONOFASICO_RULES if rule.match_type == "PREFIX"),
        key=lambda r: len(r.ncm_prefix),
        reverse=True,
    )
)
_NORMAL_ITEMS_MAP: dict[str, NormalTaxReferenceItem] = {
    item.ncm_code: item for item in NORMAL_TAX_REFERENCE_ITEMS
}


def normalize_ncm(raw_ncm: str) -> str:
    """Strip non-digits and pad/truncate to standard NCM digit string."""
    digits = re.sub(r"\D", "", raw_ncm or "")
    return digits


def format_ncm(ncm_digits: str) -> str:
    """Format 8-digit NCM as 0000.00.00."""
    clean = normalize_ncm(ncm_digits)
    if len(clean) == 8:
        return f"{clean[:4]}.{clean[4:6]}.{clean[6:]}"
    if len(clean) == 6:
        return f"{clean[:4]}.{clean[4:6]}"
    return clean or (ncm_digits or "")


def _strip_accents(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch)).lower().strip()


def classify_ncm(ncm_code: str) -> NcmClassificationResult:
    """Classify an 8-digit NCM deterministically against federal monophasic legislation."""
    clean = normalize_ncm(ncm_code)
    formatted = format_ncm(clean)

    if len(clean) < 4:
        return NcmClassificationResult(
            ncm_code=clean,
            formatted_ncm=formatted,
            is_monofasico=False,
            sector="TRIBUTACAO_NORMAL",
            sector_label="NCM Inválido / Tributação Normal",
            description="Código NCM incompleto para enquadramento monofásico",
            legal_basis="LC 123/2006 — Anexo I (Tributação Normal)",
            notes="Informe os 8 dígitos da NCM constante na NF-e/NFC-e.",
            matched_rule_prefix=None,
        )

    exact = _EXACT_RULES.get(clean)
    if exact is not None and clean not in exact.excluded_ncms:
        return NcmClassificationResult(
            ncm_code=clean,
            formatted_ncm=formatted,
            is_monofasico=True,
            sector=exact.sector,
            sector_label=exact.sector_label,
            description=exact.description,
            legal_basis=exact.legal_basis,
            notes=exact.notes,
            matched_rule_prefix=exact.ncm_prefix,
        )

    for rule in _PREFIX_RULES:
        if clean.startswith(rule.ncm_prefix) and clean not in rule.excluded_ncms:
            return NcmClassificationResult(
                ncm_code=clean,
                formatted_ncm=formatted,
                is_monofasico=True,
                sector=rule.sector,
                sector_label=rule.sector_label,
                description=rule.description,
                legal_basis=rule.legal_basis,
                notes=rule.notes,
                matched_rule_prefix=rule.ncm_prefix,
            )

    ref = _NORMAL_ITEMS_MAP.get(clean)
    if ref is not None:
        return NcmClassificationResult(
            ncm_code=clean,
            formatted_ncm=formatted,
            is_monofasico=False,
            sector=ref.sector,
            sector_label=ref.sector_label,
            description=ref.description,
            legal_basis=ref.legal_basis,
            notes=ref.notes,
            matched_rule_prefix=None,
        )

    return NcmClassificationResult(
        ncm_code=clean,
        formatted_ncm=formatted,
        is_monofasico=False,
        sector="TRIBUTACAO_NORMAL",
        sector_label="Tributação Normal (Não Monofásico)",
        description="Mercadoria sujeita à tributação normal de PIS/COFINS no Simples Nacional",
        legal_basis="LC 123/2006 — Anexo I (Tributação Normal)",
        notes="NCM não constante nas listas taxativas das Leis 10.147/2000, 10.485/2002, 13.097/2015 ou 9.718/1998. Verifique separadamente se há ICMS-ST.",
        matched_rule_prefix=None,
    )


def search_ncm_catalog(query: str, limit: int = 25) -> list[NcmSearchItem]:
    """Search the deterministic NCM catalog by NCM code or product description/keywords."""
    raw = (query or "").strip()
    digits = normalize_ncm(raw)
    text_query = _strip_accents(raw)
    results: list[NcmSearchItem] = []

    if not raw:
        for rule in MONOFASICO_RULES[:limit]:
            results.append(
                NcmSearchItem(
                    ncm_code=rule.ncm_prefix,
                    formatted_ncm=format_ncm(rule.ncm_prefix),
                    is_monofasico=True,
                    status_label="MONOFÁSICO — Alíquota Zero no Simples",
                    sector=rule.sector,
                    sector_label=rule.sector_label,
                    description=rule.description,
                    legal_basis=rule.legal_basis,
                    notes=rule.notes,
                )
            )
        return results

    seen_codes: set[str] = set()

    if len(digits) == 8:
        classified = classify_ncm(digits)
        seen_codes.add(classified.ncm_code)
        results.append(
            NcmSearchItem(
                ncm_code=classified.ncm_code,
                formatted_ncm=classified.formatted_ncm,
                is_monofasico=classified.is_monofasico,
                status_label=(
                    "MONOFÁSICO — Alíquota Zero no Simples"
                    if classified.is_monofasico
                    else "TRIBUTAÇÃO NORMAL"
                ),
                sector=classified.sector,
                sector_label=classified.sector_label,
                description=classified.description,
                legal_basis=classified.legal_basis,
                notes=classified.notes,
            )
        )

    for rule in MONOFASICO_RULES:
        if rule.ncm_prefix in seen_codes:
            continue
        haystack = _strip_accents(
            f"{rule.ncm_prefix} {rule.sector_label} {rule.description} {rule.keywords} {rule.legal_basis}"
        )
        digit_match = bool(digits) and (
            rule.ncm_prefix.startswith(digits) or digits.startswith(rule.ncm_prefix)
        )
        text_match = bool(text_query) and text_query in haystack
        if digit_match or text_match:
            seen_codes.add(rule.ncm_prefix)
            results.append(
                NcmSearchItem(
                    ncm_code=rule.ncm_prefix,
                    formatted_ncm=format_ncm(rule.ncm_prefix),
                    is_monofasico=True,
                    status_label="MONOFÁSICO — Alíquota Zero no Simples",
                    sector=rule.sector,
                    sector_label=rule.sector_label,
                    description=rule.description,
                    legal_basis=rule.legal_basis,
                    notes=rule.notes,
                )
            )
            if len(results) >= limit:
                return results

    for ref in NORMAL_TAX_REFERENCE_ITEMS:
        if ref.ncm_code in seen_codes:
            continue
        haystack = _strip_accents(
            f"{ref.ncm_code} {ref.sector_label} {ref.description} {ref.keywords} {ref.legal_basis}"
        )
        digit_match = bool(digits) and ref.ncm_code.startswith(digits)
        text_match = bool(text_query) and text_query in haystack
        if digit_match or text_match:
            seen_codes.add(ref.ncm_code)
            results.append(
                NcmSearchItem(
                    ncm_code=ref.ncm_code,
                    formatted_ncm=format_ncm(ref.ncm_code),
                    is_monofasico=False,
                    status_label="TRIBUTAÇÃO NORMAL",
                    sector=ref.sector,
                    sector_label=ref.sector_label,
                    description=ref.description,
                    legal_basis=ref.legal_basis,
                    notes=ref.notes,
                )
            )
            if len(results) >= limit:
                return results

    return results[:limit]
