"""Gerador determinístico de lotes ZIP/XML SEFAZ reais para testes e demonstração."""

from __future__ import annotations

import random
import sys
import zipfile
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from xml.sax.saxutils import escape

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.modules.xml_batch_ingestor.access_key import build_access_key  # noqa: E402

SAMPLE_BATCHES_DIR = ROOT_DIR / "sample_batches"


@dataclass(frozen=True)
class FixtureItemSpec:
    code: str
    description: str
    ncm: str
    cfop: str
    csosn: str
    unit_cents: int
    qty: int = 1
    discount_cents: int = 0
    frete_cents: int = 0
    cst_icms: str = ""


def _fmt_decimal_2(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    abs_cents = abs(cents)
    return f"{sign}{abs_cents // 100}.{abs_cents % 100:02d}"


def build_nfe_xml(
    *,
    access_key: str,
    uf_code: str,
    cnpj: str,
    company_name: str,
    model: str,
    series: int,
    number: int,
    issue_date: str,
    items: list[FixtureItemSpec],
    tp_nf: str = "1",
    c_stat: str = "100",
) -> bytes:
    """Build a valid SEFAZ nfeProc XML (NF-e 55 or NFC-e 65)."""
    det_blocks: list[str] = []
    total_vprod = 0
    total_vdesc = 0
    total_vfrete = 0
    total_vnf = 0

    for idx, item in enumerate(items, start=1):
        vprod_cents = item.unit_cents * item.qty
        total_vprod += vprod_cents
        total_vdesc += item.discount_cents
        total_vfrete += item.frete_cents
        total_vnf += vprod_cents + item.frete_cents - item.discount_cents

        unit_str = _fmt_decimal_2(item.unit_cents)
        vprod_str = _fmt_decimal_2(vprod_cents)
        vdesc_tag = f"<vDesc>{_fmt_decimal_2(item.discount_cents)}</vDesc>" if item.discount_cents > 0 else ""
        vfrete_tag = f"<vFrete>{_fmt_decimal_2(item.frete_cents)}</vFrete>" if item.frete_cents > 0 else ""

        if item.cst_icms:
            icms_block = (
                f"<ICMS><ICMS60><orig>0</orig><CST>{item.cst_icms}</CST></ICMS60></ICMS>"
                if item.cst_icms == "60"
                else f"<ICMS><ICMS00><orig>0</orig><CST>{item.cst_icms}</CST></ICMS00></ICMS>"
            )
        else:
            csosn_tag = f"ICMSSN{item.csosn}" if item.csosn in {"102", "500"} else "ICMSSN102"
            icms_block = f"<ICMS><{csosn_tag}><orig>0</orig><CSOSN>{item.csosn}</CSOSN></{csosn_tag}></ICMS>"

        det_blocks.append(
            f"""
            <det nItem="{idx}">
              <prod>
                <cProd>{escape(item.code)}</cProd>
                <cEAN>SEM GTIN</cEAN>
                <xProd>{escape(item.description)}</xProd>
                <NCM>{item.ncm}</NCM>
                <CFOP>{item.cfop}</CFOP>
                <uCom>UN</uCom>
                <qCom>{item.qty}.0000</qCom>
                <vUnCom>{unit_str}</vUnCom>
                <vProd>{vprod_str}</vProd>
                {vfrete_tag}
                {vdesc_tag}
                <indTot>1</indTot>
              </prod>
              <imposto>
                {icms_block}
                <PIS><PISSN><CST>49</CST></PISSN></PIS>
                <COFINS><COFINSSN><CST>49</CST></COFINSSN></COFINS>
              </imposto>
            </det>""".strip()
        )

    dh_emi = f"{issue_date}T14:25:10-03:00"
    xml_str = f"""<?xml version="1.0" encoding="UTF-8"?>
<nfeProc xmlns="http://www.portalfiscal.inf.br/nfe" versao="4.00">
  <NFe xmlns="http://www.portalfiscal.inf.br/nfe">
    <infNFe Id="NFe{access_key}" versao="4.00">
      <ide>
        <cUF>{uf_code}</cUF>
        <cNF>{access_key[35:43]}</cNF>
        <natOp>VENDA DE MERCADORIA</natOp>
        <mod>{model}</mod>
        <serie>{series}</serie>
        <nNF>{number}</nNF>
        <dhEmi>{dh_emi}</dhEmi>
        <tpNF>{tp_nf}</tpNF>
        <idDest>1</idDest>
        <cMunFG>3550308</cMunFG>
        <tpImp>{"4" if model == "65" else "1"}</tpImp>
        <tpEmis>1</tpEmis>
        <cDV>{access_key[-1]}</cDV>
        <tpAmb>1</tpAmb>
        <finNFe>1</finNFe>
        <indFinal>1</indFinal>
        <indPres>1</indPres>
      </ide>
      <emit>
        <CNPJ>{cnpj}</CNPJ>
        <xNome>{escape(company_name)}</xNome>
        <enderEmit><UF>SP</UF></enderEmit>
        <CRT>1</CRT>
      </emit>
      {"".join(det_blocks)}
      <total>
        <ICMSTot>
          <vBC>0.00</vBC>
          <vICMS>0.00</vICMS>
          <vProd>{_fmt_decimal_2(total_vprod)}</vProd>
          <vFrete>{_fmt_decimal_2(total_vfrete)}</vFrete>
          <vDesc>{_fmt_decimal_2(total_vdesc)}</vDesc>
          <vNF>{_fmt_decimal_2(total_vnf)}</vNF>
        </ICMSTot>
      </total>
    </infNFe>
  </NFe>
  <protNFe versao="4.00">
    <infProt>
      <tpAmb>1</tpAmb>
      <chNFe>{access_key}</chNFe>
      <dhRecbto>{dh_emi}</dhRecbto>
      <nProt>13525000{number:07d}</nProt>
      <cStat>{c_stat}</cStat>
      <xMotivo>Autorizado o uso da NF-e</xMotivo>
    </infProt>
  </protNFe>
</nfeProc>"""
    return xml_str.encode("utf-8")


def build_cancel_event_xml(*, access_key: str, cnpj: str, event_date: str) -> bytes:
    """Build a SEFAZ procEventoNFe cancellation XML (tpEvento=110111)."""
    xml_str = f"""<?xml version="1.0" encoding="UTF-8"?>
<procEventoNFe xmlns="http://www.portalfiscal.inf.br/nfe" versao="1.00">
  <evento versao="1.00">
    <infEvento Id="ID110111{access_key}01">
      <cOrgao>{access_key[:2]}</cOrgao>
      <tpAmb>1</tpAmb>
      <CNPJ>{cnpj}</CNPJ>
      <chNFe>{access_key}</chNFe>
      <dhEvento>{event_date}T16:10:00-03:00</dhEvento>
      <tpEvento>110111</tpEvento>
      <nSeqEvento>1</nSeqEvento>
      <verEvento>1.00</verEvento>
      <detEvento versao="1.00">
        <descEvento>Cancelamento</descEvento>
        <nProt>135250000000100</nProt>
        <xJust>Erro de digitacao no caixa PDV durante emissao ao consumidor</xJust>
      </detEvento>
    </infEvento>
  </evento>
  <retEvento versao="1.00">
    <infRetEvento>
      <tpAmb>1</tpAmb>
      <cStat>135</cStat>
      <xMotivo>Evento registrado e vinculado a NF-e</xMotivo>
      <chNFe>{access_key}</chNFe>
      <tpEvento>110111</tpEvento>
    </infRetEvento>
  </retEvento>
</procEventoNFe>"""
    return xml_str.encode("utf-8")


def _generate_drogaria_zip(rng: random.Random, target_dir: Path) -> Path:
    cnpj = "12345678000190"
    company = "DROGARIA SAUDE TOTAL LTDA"
    uf = "35"
    dates = [
        ("2025-09", "2509", 12),
        ("2025-10", "2510", 12),
        ("2025-11", "2511", 11),
    ]
    catalog = [
        FixtureItemSpec("MED001", "DIPIRONA MONOIDRATADA 1G CX 10 CPR", "30049099", "5405", "500", 1890),
        FixtureItemSpec("MED002", "LOSARTANA POTASSICA 50MG 30 CPR", "30049069", "5405", "500", 2450),
        FixtureItemSpec("MED003", "AZITROMICINA 500MG 5 CPR", "30042099", "5405", "500", 3290),
        FixtureItemSpec("MED004", "AMOXICILINA 500MG 21 CAPS", "30041019", "5405", "500", 2990),
        FixtureItemSpec("COS001", "PROTETOR SOLAR FPS 60 TOQUE SECO 200ML", "33049990", "5405", "500", 7990),
        FixtureItemSpec("COS002", "SHAMPOO ANTICASPA DERMOCOSMETICO 200ML", "33051000", "5405", "500", 5490),
        FixtureItemSpec("HIG001", "CREME DENTAL SENSITIVE 90G", "33061000", "5405", "500", 1650),
        FixtureItemSpec("HIG002", "DESODORANTE AEROSOL CLINICAL 150ML", "33072010", "5405", "500", 2390),
        # Controles negativos obrigatórios (NÃO monofásicos)
        FixtureItemSpec("NEG001", "ENXAGUATORIO BUCAL MENTA 500ML", "33069000", "5405", "500", 2890),
        FixtureItemSpec("NEG002", "SUPLEMENTO POLIVITAMINICO A-Z 60 CAPS", "21069030", "5102", "102", 6490),
    ]

    zip_path = target_dir / "lote_drogaria_saude_total.zip"
    cancelled_candidates: list[tuple[str, str]] = []
    nf_num = 1001

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for ym, aamm, count in dates:
            for idx in range(count):
                day = 2 + (idx * 2) % 27
                issue_date = f"{ym}-{day:02d}"
                key = build_access_key(
                    uf_code=uf,
                    aamm=aamm,
                    cnpj=cnpj,
                    model="65",
                    series=1,
                    number=nf_num,
                    numeric_code=70000000 + nf_num,
                )
                picked = [
                    catalog[(nf_num + k) % len(catalog)]
                    for k in range(4)
                ]
                items: list[FixtureItemSpec] = []
                for pos, base in enumerate(picked):
                    qty = rng.randint(1, 5) + (pos % 2)
                    disc = 150 if pos == 0 and nf_num % 3 == 0 else 0
                    items.append(
                        FixtureItemSpec(
                            code=base.code,
                            description=base.description,
                            ncm=base.ncm,
                            cfop=base.cfop,
                            csosn=base.csosn,
                            unit_cents=base.unit_cents,
                            qty=qty,
                            discount_cents=disc,
                        )
                    )
                xml_bytes = build_nfe_xml(
                    access_key=key,
                    uf_code=uf,
                    cnpj=cnpj,
                    company_name=company,
                    model="65",
                    series=1,
                    number=nf_num,
                    issue_date=issue_date,
                    items=items,
                )
                zf.writestr(f"{ym}/NFCe_{key}.xml", xml_bytes)
                if nf_num in (1005, 1020):
                    cancelled_candidates.append((key, issue_date))
                nf_num += 1

        # Gera 2 eventos de cancelamento (110111) exatamente para 2 NFC-es do lote (35 cupons -> 2 cancelados)
        for ev_idx, (c_key, c_date) in enumerate(cancelled_candidates, start=1):
            ev_xml = build_cancel_event_xml(access_key=c_key, cnpj=cnpj, event_date=c_date)
            zf.writestr(f"eventos/procEventoCanc_{ev_idx}_{c_key}.xml", ev_xml)

    return zip_path


def _generate_autopecas_zip(rng: random.Random, target_dir: Path) -> Path:
    cnpj = "45987123000155"
    company = "AUTOPECAS MOTORFORTE COMERCIO LTDA"
    uf = "35"
    dates = [
        ("2025-09", "2509", 9),
        ("2025-10", "2510", 8),
        ("2025-11", "2511", 8),
    ]
    catalog = [
        # Mono + ST (CFOP 5405 / CSOSN 500)
        FixtureItemSpec("AUT001", "BATERIA AUTOMOTIVA 60AH SELADA", "85071090", "5405", "500", 48900),
        FixtureItemSpec("AUT002", "JOGO PASTILHA FREIO DIANTEIRA", "87083019", "5405", "500", 16500),
        FixtureItemSpec("AUT003", "PNEU ARO 15 195/65 R15 PASSEIO", "40111000", "5405", "500", 39900),
        FixtureItemSpec("AUT004", "FILTRO DE OLEO MOTOR BLINDADO", "84212300", "5405", "500", 4290),
        FixtureItemSpec("AUT005", "KIT AMORTECEDOR DIANTEIRO PAR", "87088000", "5405", "500", 56000),
        # Mono sem ST (CFOP 5102 / CSOSN 102)
        FixtureItemSpec("AUT006", "VELA DE IGNICAO IRIDIUM JOGO", "85111000", "5102", "102", 21000),
        # ST apenas (NÃO monofásico - óleo lubrificante)
        FixtureItemSpec("ST001", "OLEO LUBRIFICANTE SINTETICO 5W30 1L", "27101932", "5405", "500", 5400),
        # Tributação normal (NÃO monofásico e SEM ST)
        FixtureItemSpec("NORM01", "ADITIVO PARA RADIADOR ORGANICO 1L", "38200000", "5102", "102", 3490),
    ]

    zip_path = target_dir / "lote_autopecas_motorforte.zip"
    nf_num = 2001

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for ym, aamm, count in dates:
            for idx in range(count):
                day = 3 + (idx * 3) % 26
                issue_date = f"{ym}-{day:02d}"
                model = "55" if idx % 2 == 0 else "65"
                key = build_access_key(
                    uf_code=uf,
                    aamm=aamm,
                    cnpj=cnpj,
                    model=model,
                    series=1,
                    number=nf_num,
                    numeric_code=80000000 + nf_num,
                )
                picked = [catalog[(nf_num + k) % len(catalog)] for k in range(3)]
                items: list[FixtureItemSpec] = []
                for pos, base in enumerate(picked):
                    qty = rng.randint(1, 3)
                    frete = 1200 if model == "55" and pos == 0 else 0
                    items.append(
                        FixtureItemSpec(
                            code=base.code,
                            description=base.description,
                            ncm=base.ncm,
                            cfop=base.cfop,
                            csosn=base.csosn,
                            unit_cents=base.unit_cents,
                            qty=qty,
                            frete_cents=frete,
                        )
                    )
                if nf_num == 2001:
                    # Item de bonificação (CFOP 5910) para validar filtro estrito comercial
                    items.append(
                        FixtureItemSpec(
                            code="BON01",
                            description="BRINDE CHAVEIRO PROMOCIONAL BONIFICACAO",
                            ncm="87089990",
                            cfop="5910",
                            csosn="102",
                            unit_cents=1500,
                            qty=2,
                        )
                    )
                xml_bytes = build_nfe_xml(
                    access_key=key,
                    uf_code=uf,
                    cnpj=cnpj,
                    company_name=company,
                    model=model,
                    series=1,
                    number=nf_num,
                    issue_date=issue_date,
                    items=items,
                )
                prefix = "NFe" if model == "55" else "NFCe"
                zf.writestr(f"{ym}/{prefix}_{key}.xml", xml_bytes)
                nf_num += 1

    return zip_path


def _generate_bebidas_zip(rng: random.Random, target_dir: Path) -> Path:
    cnpj = "78912345000122"
    company = "EMPORIO BEBIDAS EXPRESS LTDA"
    uf = "35"
    dates = [
        ("2025-09", "2509", 10),
        ("2025-10", "2510", 10),
        ("2025-11", "2511", 10),
    ]
    catalog = [
        FixtureItemSpec("BEB001", "CERVEJA PURO MALTE LATA 350ML FARDO 12UN", "22030000", "5405", "500", 4990),
        FixtureItemSpec("BEB002", "REFRIGERANTE COLA PET 2L FARDO 6UN", "22021000", "5405", "500", 5890),
        FixtureItemSpec("BEB003", "AGUA MINERAL SEM GAS 500ML FARDO 12UN", "22011000", "5405", "500", 1990),
        FixtureItemSpec("BEB004", "ENERGETICO TROPICAL LATA 473ML CX 6UN", "22029900", "5405", "500", 5390),
        # Controles normais
        FixtureItemSpec("NORM01", "CARVAO VEGETAL EUCALIPTO 4KG", "44029000", "5102", "102", 2490),
        FixtureItemSpec("NORM02", "GELO EM CUBOS FILTRADO PACOTE 5KG", "22019000", "5102", "102", 1690),
        FixtureItemSpec("NORM03", "AMENDOIM CROCANTE PETISCO 500G", "19059090", "5102", "102", 1850),
    ]

    zip_path = target_dir / "lote_emporio_bebidas_express.zip"
    nf_num = 3001

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for ym, aamm, count in dates:
            for idx in range(count):
                day = 1 + (idx * 2) % 28
                issue_date = f"{ym}-{day:02d}"
                key = build_access_key(
                    uf_code=uf,
                    aamm=aamm,
                    cnpj=cnpj,
                    model="65",
                    series=1,
                    number=nf_num,
                    numeric_code=90000000 + nf_num,
                )
                picked = [catalog[(nf_num + k) % len(catalog)] for k in range(3)]
                items = [
                    FixtureItemSpec(
                        code=base.code,
                        description=base.description,
                        ncm=base.ncm,
                        cfop=base.cfop,
                        csosn=base.csosn,
                        unit_cents=base.unit_cents,
                        qty=rng.randint(2, 6),
                    )
                    for base in picked
                ]
                xml_bytes = build_nfe_xml(
                    access_key=key,
                    uf_code=uf,
                    cnpj=cnpj,
                    company_name=company,
                    model="65",
                    series=1,
                    number=nf_num,
                    issue_date=issue_date,
                    items=items,
                )
                zf.writestr(f"{ym}/NFCe_{key}.xml", xml_bytes)
                nf_num += 1

    return zip_path


def generate_all_fixtures(target_dir: Path | None = None) -> list[Path]:
    """Generate the 3 realistic SEFAZ sample ZIP batches."""
    out_dir = target_dir or SAMPLE_BATCHES_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(2026)
    return [
        _generate_drogaria_zip(rng, out_dir),
        _generate_autopecas_zip(rng, out_dir),
        _generate_bebidas_zip(rng, out_dir),
    ]


if __name__ == "__main__":
    generated = generate_all_fixtures()
    for path in generated:
        print(f"Generated fixture: {path} ({path.stat().st_size} bytes)")
