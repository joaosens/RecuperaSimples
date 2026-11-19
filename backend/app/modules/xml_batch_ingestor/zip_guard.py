"""Proteção estrita contra Zip Bombs e Path Traversal na extração de arquivos .ZIP."""

from __future__ import annotations

import io
import zipfile
from pathlib import PurePosixPath

DEFAULT_MAX_FILES = 5000
DEFAULT_MAX_UNCOMPRESSED_MB = 200
SUSPICIOUS_COMPRESSION_RATIO = 100
RATIO_CHECK_MIN_UNCOMPRESSED_BYTES = 1_048_576  # 1 MiB
READ_CHUNK_BYTES = 65_536
NESTED_ARCHIVE_EXTENSIONS = (".zip", ".gz", ".tar", ".tgz", ".7z", ".rar", ".bz2")


class ZipSecurityError(ValueError):
    """Violação de segurança detectada na inspeção do arquivo .ZIP."""


def _is_unsafe_member_path(filename: str) -> bool:
    if not filename or "\x00" in filename:
        return True
    if any(ord(ch) < 32 for ch in filename):
        return True
    if ":" in filename:
        return True
    if filename.startswith("/") or filename.startswith("\\"):
        return True
    normalized = filename.replace("\\", "/")
    parts = PurePosixPath(normalized).parts
    return any(part == ".." for part in parts)


def _is_posix_symlink(info: zipfile.ZipInfo) -> bool:
    mode = (info.external_attr >> 16) & 0o170000
    return mode == 0o120000


def extract_xml_files_from_zip(
    zip_bytes: bytes,
    *,
    max_files: int = DEFAULT_MAX_FILES,
    max_uncompressed_mb: int = DEFAULT_MAX_UNCOMPRESSED_MB,
) -> list[tuple[str, bytes]]:
    """Inspect ZIP headers before reading and safely extract XML payloads in streaming chunks."""
    if not zip_bytes:
        raise ZipSecurityError("Arquivo .zip vazio.")

    max_uncompressed_bytes = max_uncompressed_mb * 1024 * 1024
    if len(zip_bytes) > max_uncompressed_bytes:
        raise ZipSecurityError(
            f"Arquivo .zip excede o limite máximo de {max_uncompressed_mb} MB."
        )

    try:
        zf = zipfile.ZipFile(io.BytesIO(zip_bytes), "r")
    except zipfile.BadZipFile as exc:
        raise ZipSecurityError("Arquivo .zip inválido ou corrompido.") from exc

    extracted: list[tuple[str, bytes]] = []
    with zf:
        infos = zf.infolist()
        if len(infos) > max_files * 2:
            raise ZipSecurityError(
                f"Lote excede o limite de segurança de entradas no ZIP ({len(infos)} entradas)."
            )

        declared_total_size = 0
        xml_infos: list[zipfile.ZipInfo] = []

        for info in infos:
            if _is_unsafe_member_path(info.filename):
                raise ZipSecurityError(f"Caminho inseguro detectado no ZIP: '{info.filename}'")
            if _is_posix_symlink(info):
                raise ZipSecurityError(f"Link simbólico bloqueado no ZIP: '{info.filename}'")
            if info.is_dir():
                continue

            lower_name = info.filename.lower()
            if lower_name.endswith(NESTED_ARCHIVE_EXTENSIONS):
                raise ZipSecurityError(
                    f"Arquivo compactado aninhado bloqueado por segurança: '{info.filename}'"
                )

            if info.file_size < 0 or info.compress_size < 0:
                raise ZipSecurityError(f"Cabeçalho de tamanho inválido no ZIP: '{info.filename}'")

            declared_total_size += info.file_size
            if declared_total_size > max_uncompressed_bytes:
                raise ZipSecurityError(
                    f"Tamanho descomprimido declarado excede o limite de {max_uncompressed_mb} MB."
                )

            if info.file_size > RATIO_CHECK_MIN_UNCOMPRESSED_BYTES:
                if info.compress_size == 0 or info.file_size > (
                    info.compress_size * SUSPICIOUS_COMPRESSION_RATIO
                ):
                    raise ZipSecurityError(
                        f"Taxa de compressão suspeita (possível Zip Bomb) em '{info.filename}'."
                    )

            if lower_name.endswith(".xml"):
                xml_infos.append(info)
                if len(xml_infos) > max_files:
                    raise ZipSecurityError(
                        f"Lote excede o limite de segurança de {max_files} arquivos XML no ZIP."
                    )

        actual_total_read = 0
        for info in xml_infos:
            chunks: list[bytes] = []
            entry_read = 0
            with zf.open(info, "r") as stream:
                while True:
                    chunk = stream.read(READ_CHUNK_BYTES)
                    if not chunk:
                        break
                    chunk_len = len(chunk)
                    entry_read += chunk_len
                    actual_total_read += chunk_len
                    if actual_total_read > max_uncompressed_bytes:
                        raise ZipSecurityError(
                            f"Volume real descomprimido excedeu o limite de {max_uncompressed_mb} MB."
                        )
                    if entry_read > RATIO_CHECK_MIN_UNCOMPRESSED_BYTES:
                        if info.compress_size == 0 or entry_read > (
                            info.compress_size * SUSPICIOUS_COMPRESSION_RATIO
                        ):
                            raise ZipSecurityError(
                                f"Explosão de bytes durante descompressão (Zip Bomb) em '{info.filename}'."
                            )
                    chunks.append(chunk)
            extracted.append((info.filename, b"".join(chunks)))

    return extracted
