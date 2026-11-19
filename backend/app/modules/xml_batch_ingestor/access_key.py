"""Validação e geração determinística de chaves de acesso SEFAZ (44 dígitos, Módulo 11)."""

from __future__ import annotations

import re
from dataclasses import dataclass

VALID_UF_CODES = {
    "11", "12", "13", "14", "15", "16", "17",
    "21", "22", "23", "24", "25", "26", "27", "28", "29",
    "31", "32", "33", "35",
    "41", "42", "43",
    "50", "51", "52", "53",
}


class AccessKeyError(ValueError):
    """Erro de validação estrutural ou de dígito verificador na chave de acesso."""


@dataclass(frozen=True)
class AccessKeyInfo:
    """Campos extraídos de uma chave de acesso NF-e/NFC-e válida."""

    key: str
    uf_code: str
    aamm: str
    cnpj: str
    model: str
    series: str
    number: str
    emission_type: str
    numeric_code: str
    dv: int


def compute_mod11_dv(key_43: str) -> int:
    """Compute SEFAZ Módulo-11 check digit over the first 43 digits of a NFe/NFCe key."""
    if len(key_43) != 43 or not key_43.isdigit():
        raise AccessKeyError("A base da chave deve conter exatamente 43 dígitos numéricos.")

    weights = [2, 3, 4, 5, 6, 7, 8, 9]
    total = 0
    for idx, ch in enumerate(reversed(key_43)):
        total += int(ch) * weights[idx % 8]

    remainder = total % 11
    dv = 11 - remainder
    return 0 if dv >= 10 else dv


def validate_access_key(raw_key: str) -> AccessKeyInfo:
    """Validate 44-digit SEFAZ access key structure and Módulo-11 check digit."""
    clean = re.sub(r"\D", "", raw_key or "")
    if clean.lower().startswith("nfe"):
        clean = clean[3:]
    if len(clean) != 44 or not clean.isdigit():
        raise AccessKeyError(f"Chave de acesso inválida (esperados 44 dígitos): '{raw_key}'")

    uf_code = clean[0:2]
    if uf_code not in VALID_UF_CODES:
        raise AccessKeyError(f"Código UF inválido na chave de acesso: '{uf_code}'")

    aamm = clean[2:6]
    month = int(aamm[2:4])
    if month < 1 or month > 12:
        raise AccessKeyError(f"Mês AAMM inválido na chave de acesso: '{aamm}'")

    cnpj = clean[6:20]
    model = clean[20:22]
    if model not in {"55", "65"}:
        raise AccessKeyError(f"Modelo fiscal não suportado na chave: '{model}'")

    series = clean[22:25]
    number = clean[25:34]
    emission_type = clean[34:35]
    numeric_code = clean[35:43]
    provided_dv = int(clean[43])
    expected_dv = compute_mod11_dv(clean[:43])
    if provided_dv != expected_dv:
        raise AccessKeyError(
            f"Dígito verificador Módulo-11 inválido para chave {clean}: esperado {expected_dv}, recebido {provided_dv}"
        )

    return AccessKeyInfo(
        key=clean,
        uf_code=uf_code,
        aamm=aamm,
        cnpj=cnpj,
        model=model,
        series=series,
        number=number,
        emission_type=emission_type,
        numeric_code=numeric_code,
        dv=provided_dv,
    )


def build_access_key(
    *,
    uf_code: str,
    aamm: str,
    cnpj: str,
    model: str,
    series: int,
    number: int,
    numeric_code: int,
    emission_type: str = "1",
) -> str:
    """Build a valid 44-digit SEFAZ access key with Módulo-11 check digit."""
    cnpj_digits = re.sub(r"\D", "", cnpj).zfill(14)[:14]
    key_43 = (
        f"{uf_code.zfill(2)}"
        f"{aamm}"
        f"{cnpj_digits}"
        f"{model.zfill(2)}"
        f"{series:03d}"
        f"{number:09d}"
        f"{emission_type}"
        f"{numeric_code:08d}"
    )
    dv = compute_mod11_dv(key_43)
    full_key = f"{key_43}{dv}"
    validate_access_key(full_key)
    return full_key
