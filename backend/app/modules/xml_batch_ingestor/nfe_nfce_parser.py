"""Parser seguro (defusedxml) de NF-e (55), NFC-e (65) e Eventos de Cancelamento (110111)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
from typing import Iterable
from xml.etree.ElementTree import Element, ParseError

from defusedxml import ElementTree as DefusedET
from defusedxml.common import DefusedXmlException

from app.modules.xml_batch_ingestor.access_key import AccessKeyError, validate_access_key

COMMERCIAL_SALE_CFOPS: frozenset[str] = frozenset(
    {
        "5101", "5102", "5401", "5403", "5405", "5655", "5656",
        "6101", "6102", "6108", "6401", "6403", "6404", "6655", "6656",
    }
)
ICMS_ST_RETAIL_CFOPS: frozenset[str] = frozenset({"5405", "5403", "5656", "6404"})
CANCEL_EVENT_CODES: frozenset[str] = frozenset({"110111", "110112"})
AUTHORIZED_CSTAT_CODES: frozenset[str] = frozenset({"100", "150"})
CANCELLED_PROTOCOL_CSTAT_CODES: frozenset[str] = frozenset({"101", "151", "155", "218"})
ACCEPTED_EVENT_CSTAT_CODES: frozenset[str] = frozenset({"135", "136", "155"})
XML_DECL_ENCODING_RE = re.compile(
    r'^(<\?xml[^>]*?)\s+encoding\s*=\s*(["\'])[^"\']*\2([^>]*?\?>)',
    flags=re.IGNORECASE,
)
C1_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")


class XmlSecurityError(ValueError):
    """Erro de segurança XML (XXE, Billion Laughs, DTD proibido)."""


@dataclass(frozen=True)
class ParsedSaleItem:
    """Item comercial validado extraído de tag <det>."""

    item_number: int
    product_code: str
    product_description: str
    ncm: str
    cfop: str
    csosn: str
    cst_icms: str
    quantity_str: str
    v_prod_cents: int
    v_frete_cents: int
    v_seg_cents: int
    v_outro_cents: int
    v_desc_cents: int
    net_revenue_cents: int


@dataclass(frozen=True)
class ParsedInvoice:
    """NF-e ou NFC-e autorizada e ativa (não cancelada)."""

    access_key: str
    model: str
    invoice_number: str
    series: str
    issue_date: str
    competency: str
    emit_cnpj: str
    emit_name: str
    total_vnf_cents: int
    commercial_revenue_cents: int
    items: tuple[ParsedSaleItem, ...]


@dataclass(frozen=True)
class BatchParseResult:
    """Resultado consolidado da ingestão determinística do lote XML/ZIP."""

    invoices: tuple[ParsedInvoice, ...]
    xml_files_scanned: int
    cancelled_keys: tuple[str, ...]
    cancelled_ignored_count: int
    duplicate_ignored_count: int
    non_authorized_ignored_count: int
    non_commercial_items_ignored_count: int
    malformed_xml_count: int


def _local_name(tag: str) -> str:
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


def _find_child(elem: Element | None, name: str) -> Element | None:
    if elem is None:
        return None
    for child in elem:
        if _local_name(child.tag) == name:
            return child
    return None


def _find_all_children(elem: Element | None, name: str) -> list[Element]:
    if elem is None:
        return []
    return [child for child in elem if _local_name(child.tag) == name]


def _find_descendant(elem: Element | None, name: str) -> Element | None:
    if elem is None:
        return None
    for node in elem.iter():
        if node is not elem and _local_name(node.tag) == name:
            return node
    return None


def _child_text(elem: Element | None, name: str, default: str = "") -> str:
    node = _find_child(elem, name)
    if node is None or node.text is None:
        return default
    return node.text.strip()


def _parse_money_to_cents(raw: str) -> int:
    clean = (raw or "").strip()
    if not clean:
        return 0
    try:
        with localcontext() as ctx:
            ctx.prec = 28
            val = Decimal(clean)
            return int((val * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    except InvalidOperation:
        return 0


def _extract_key_from_inf_nfe(inf_nfe: Element, root: Element) -> str | None:
    prot_nfe = _find_descendant(root, "protNFe")
    inf_prot = _find_child(prot_nfe, "infProt")
    ch_prot = _child_text(inf_prot, "chNFe")
    if ch_prot:
        return re.sub(r"\D", "", ch_prot)

    raw_id = inf_nfe.attrib.get("Id", "")
    if raw_id:
        digits = re.sub(r"\D", "", raw_id)
        if len(digits) == 44:
            return digits
    return None


def _extract_cancel_event_keys(root: Element) -> list[str]:
    """Extract all accepted cancellation keys (110111 / 110112) from single or batch event XMLs."""
    root_name = _local_name(root.tag)
    if root_name not in {"procEventoNFe", "evento", "retEvento", "envEvento", "retEnvEvento"}:
        return []

    event_containers: list[Element] = []
    if root_name in {"envEvento", "retEnvEvento"}:
        event_containers.extend(_find_all_children(root, "evento"))
        event_containers.extend(_find_all_children(root, "retEvento"))
    if not event_containers:
        event_containers = [root]

    keys: list[str] = []
    for container in event_containers:
        tp_evento = ""
        ch_nfe = ""
        c_stat = ""

        inf_evento = _find_descendant(container, "infEvento")
        if inf_evento is not None:
            tp_evento = _child_text(inf_evento, "tpEvento")
            ch_nfe = _child_text(inf_evento, "chNFe")

        inf_ret = _find_descendant(container, "infRetEvento")
        if inf_ret is not None:
            tp_evento = tp_evento or _child_text(inf_ret, "tpEvento")
            ch_nfe = ch_nfe or _child_text(inf_ret, "chNFe")
            c_stat = _child_text(inf_ret, "cStat")
        else:
            ret_ev = _find_descendant(container, "retEvento")
            ret_inf = _find_child(ret_ev, "infEvento")
            if ret_inf is not None:
                tp_evento = tp_evento or _child_text(ret_inf, "tpEvento")
                ch_nfe = ch_nfe or _child_text(ret_inf, "chNFe")
                c_stat = _child_text(ret_inf, "cStat")

        if tp_evento not in CANCEL_EVENT_CODES:
            continue
        if c_stat and c_stat not in ACCEPTED_EVENT_CSTAT_CODES:
            continue

        clean_key = re.sub(r"\D", "", ch_nfe)
        if len(clean_key) == 44:
            keys.append(clean_key)
    return keys


def decode_xml_bytes_safe(xml_bytes: bytes) -> bytes:
    """Normalize Brazilian encodings (UTF-8 w/ or w/o BOM, CP1252, ISO-8859-1) into clean UTF-8."""
    cleaned = xml_bytes.lstrip(b"\xef\xbb\xbf \t\r\n").rstrip(b"\x00 \t\r\n")
    if not cleaned:
        return b""

    text: str | None = None
    for enc in ("utf-8-sig", "cp1252", "iso-8859-1"):
        try:
            text = cleaned.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text = cleaned.decode("iso-8859-1", errors="replace")

    text = C1_CONTROL_CHARS_RE.sub("", text).lstrip()
    text = XML_DECL_ENCODING_RE.sub(r'\1 encoding="UTF-8"\3', text, count=1)
    return text.encode("utf-8")


def _parse_single_xml_safe(xml_bytes: bytes) -> Element | None:
    normalized_bytes = decode_xml_bytes_safe(xml_bytes)
    if not normalized_bytes:
        return None
    try:
        return DefusedET.fromstring(
            normalized_bytes,
            forbid_dtd=True,
            forbid_entities=True,
            forbid_external=True,
        )
    except DefusedXmlException as exc:
        raise XmlSecurityError(f"Payload XML inseguro bloqueado (XXE/DTD/Entity): {exc}") from exc
    except ParseError:
        return None


def parse_xml_batch(xml_entries: Iterable[tuple[str, bytes]]) -> BatchParseResult:
    """Parse XML documents, remove cancelled/duplicate/non-commercial entries, and return valid sales."""
    parsed_roots: list[tuple[str, Element]] = []
    xml_files_scanned = 0
    malformed_xml_count = 0

    for filename, payload in xml_entries:
        xml_files_scanned += 1
        root = _parse_single_xml_safe(payload)
        if root is None:
            malformed_xml_count += 1
            continue
        parsed_roots.append((filename, root))

    # Pass 1: coletar todas as chaves canceladas via evento 110111 / 110112.
    cancelled_keys_set: set[str] = set()
    for _, root in parsed_roots:
        for cancel_key in _extract_cancel_event_keys(root):
            cancelled_keys_set.add(cancel_key)

    # Pass 2: processar NF-es e NFC-es ativas, deduplicando por chNFe e filtrando CFOPs comerciais.
    seen_keys: set[str] = set()
    invoices: list[ParsedInvoice] = []
    cancelled_ignored_count = 0
    duplicate_ignored_count = 0
    non_authorized_ignored_count = 0
    non_commercial_items_ignored_count = 0

    for _, root in parsed_roots:
        root_name = _local_name(root.tag)
        if root_name in {"procEventoNFe", "evento", "retEvento", "envEvento", "retEnvEvento"}:
            continue
        if root_name in {"inutNFe", "procInutNFe", "retInutNFe"}:
            non_authorized_ignored_count += 1
            continue

        inf_nfe = _find_descendant(root, "infNFe")
        if inf_nfe is None:
            continue

        raw_key = _extract_key_from_inf_nfe(inf_nfe, root)
        if not raw_key:
            malformed_xml_count += 1
            continue

        try:
            key_info = validate_access_key(raw_key)
        except AccessKeyError:
            malformed_xml_count += 1
            continue

        access_key = key_info.key

        # Verificar cancelamento antes de duplicidade? Se já cancelada, expurga sempre.
        if access_key in cancelled_keys_set:
            if access_key not in seen_keys:
                seen_keys.add(access_key)
                cancelled_ignored_count += 1
            else:
                duplicate_ignored_count += 1
            continue

        if access_key in seen_keys:
            duplicate_ignored_count += 1
            continue

        prot_nfe = _find_descendant(root, "protNFe")
        inf_prot = _find_child(prot_nfe, "infProt")
        c_stat = _child_text(inf_prot, "cStat")
        if inf_prot is not None and c_stat:
            if c_stat in CANCELLED_PROTOCOL_CSTAT_CODES:
                seen_keys.add(access_key)
                cancelled_keys_set.add(access_key)
                cancelled_ignored_count += 1
                continue
            if c_stat not in AUTHORIZED_CSTAT_CODES:
                seen_keys.add(access_key)
                non_authorized_ignored_count += 1
                continue

        ide = _find_child(inf_nfe, "ide")
        emit = _find_child(inf_nfe, "emit")
        if ide is None or emit is None:
            malformed_xml_count += 1
            continue

        tp_nf = _child_text(ide, "tpNF", "1")
        fin_nfe = _child_text(ide, "finNFe", "1")
        if tp_nf != "1" or fin_nfe in {"3", "4"}:
            seen_keys.add(access_key)
            non_authorized_ignored_count += 1
            continue

        model = _child_text(ide, "mod", key_info.model)
        if model not in {"55", "65"}:
            seen_keys.add(access_key)
            non_authorized_ignored_count += 1
            continue

        dh_emi = _child_text(ide, "dhEmi") or _child_text(ide, "dEmi")
        if len(dh_emi) >= 10 and dh_emi[4] == "-" and dh_emi[7] == "-":
            issue_date = dh_emi[:10]
            competency = dh_emi[:7]
        else:
            yy = key_info.aamm[:2]
            mm = key_info.aamm[2:4]
            competency = f"20{yy}-{mm}"
            issue_date = f"{competency}-01"

        seen_keys.add(access_key)

        items: list[ParsedSaleItem] = []
        commercial_revenue_cents = 0

        for det in _find_all_children(inf_nfe, "det"):
            prod = _find_child(det, "prod")
            if prod is None:
                continue

            cfop = re.sub(r"\D", "", _child_text(prod, "CFOP"))
            if cfop not in COMMERCIAL_SALE_CFOPS:
                non_commercial_items_ignored_count += 1
                continue

            ncm = re.sub(r"\D", "", _child_text(prod, "NCM"))
            v_prod = _parse_money_to_cents(_child_text(prod, "vProd"))
            v_frete = _parse_money_to_cents(_child_text(prod, "vFrete"))
            v_seg = _parse_money_to_cents(_child_text(prod, "vSeg"))
            v_outro = _parse_money_to_cents(_child_text(prod, "vOutro"))
            v_desc = _parse_money_to_cents(_child_text(prod, "vDesc"))
            net_revenue = max(0, v_prod + v_frete + v_seg + v_outro - v_desc)

            imposto = _find_child(det, "imposto")
            icms_group = _find_child(imposto, "ICMS")
            csosn = ""
            cst_icms = ""
            if icms_group is not None:
                for icms_variant in icms_group:
                    csosn = csosn or _child_text(icms_variant, "CSOSN")
                    cst_icms = cst_icms or _child_text(icms_variant, "CST")

            n_item_raw = det.attrib.get("nItem", str(len(items) + 1))
            try:
                item_number = int(n_item_raw)
            except ValueError:
                item_number = len(items) + 1

            commercial_revenue_cents += net_revenue
            items.append(
                ParsedSaleItem(
                    item_number=item_number,
                    product_code=_child_text(prod, "cProd"),
                    product_description=_child_text(prod, "xProd"),
                    ncm=ncm,
                    cfop=cfop,
                    csosn=csosn,
                    cst_icms=cst_icms,
                    quantity_str=_child_text(prod, "qCom", "1"),
                    v_prod_cents=v_prod,
                    v_frete_cents=v_frete,
                    v_seg_cents=v_seg,
                    v_outro_cents=v_outro,
                    v_desc_cents=v_desc,
                    net_revenue_cents=net_revenue,
                )
            )

        total_node = _find_child(inf_nfe, "total")
        icms_tot = _find_child(total_node, "ICMSTot")
        total_vnf_cents = _parse_money_to_cents(_child_text(icms_tot, "vNF"))

        invoices.append(
            ParsedInvoice(
                access_key=access_key,
                model=model,
                invoice_number=_child_text(ide, "nNF", str(int(key_info.number))),
                series=_child_text(ide, "serie", str(int(key_info.series))),
                issue_date=issue_date,
                competency=competency,
                emit_cnpj=re.sub(r"\D", "", _child_text(emit, "CNPJ", key_info.cnpj)),
                emit_name=_child_text(emit, "xNome"),
                total_vnf_cents=total_vnf_cents or commercial_revenue_cents,
                commercial_revenue_cents=commercial_revenue_cents,
                items=tuple(items),
            )
        )

    return BatchParseResult(
        invoices=tuple(invoices),
        xml_files_scanned=xml_files_scanned,
        cancelled_keys=tuple(sorted(cancelled_keys_set)),
        cancelled_ignored_count=cancelled_ignored_count,
        duplicate_ignored_count=duplicate_ignored_count,
        non_authorized_ignored_count=non_authorized_ignored_count,
        non_commercial_items_ignored_count=non_commercial_items_ignored_count,
        malformed_xml_count=malformed_xml_count,
    )
