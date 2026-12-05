import http.client
import os
import re
import ssl
import struct
import subprocess
import tempfile
from urllib.parse import urlsplit


def _attribute(tag: int, name: str, value: str) -> bytes:
    name_bytes = name.encode("utf-8")
    value_bytes = value.encode("utf-8")
    return bytes([tag]) + struct.pack(">H", len(name_bytes)) + name_bytes + struct.pack(">H", len(value_bytes)) + value_bytes


def _read_job_id(response: bytes) -> int | None:
    if len(response) < 8:
        return None
    pos = 8
    last_name = b""
    while pos < len(response):
        tag = response[pos]
        pos += 1
        if tag == 0x03:  # end-of-attributes
            break
        if tag <= 0x0F:  # delimiter tag
            continue
        if pos + 2 > len(response):
            break
        name_len = struct.unpack_from(">H", response, pos)[0]
        pos += 2
        if pos + name_len + 2 > len(response):
            break
        name = response[pos : pos + name_len] or last_name
        pos += name_len
        value_len = struct.unpack_from(">H", response, pos)[0]
        pos += 2
        if pos + value_len > len(response):
            break
        value = response[pos : pos + value_len]
        pos += value_len
        last_name = name
        if name == b"job-id" and len(value) == 4:
            return struct.unpack(">i", value)[0]
    return None


def submit_pdf(pdf_bytes: bytes, printer_uri: str) -> dict:
    parsed = urlsplit(printer_uri)
    if parsed.scheme not in {"ipp", "ipps"} or not parsed.hostname or not parsed.path:
        raise ValueError("PRINTER_IPP_URI must be a complete ipp:// or ipps:// printer queue URI")

    if parsed.scheme == "ipp":
        queue_name = parsed.path.rstrip("/").rsplit("/", 1)[-1]
        if not queue_name:
            raise ValueError("PRINTER_IPP_URI must include a printer queue name")
        with tempfile.NamedTemporaryFile(suffix=".pdf") as pdf_file:
            pdf_file.write(pdf_bytes)
            pdf_file.flush()
            command = [
                "lp",
                "-h", f"{parsed.hostname}:{parsed.port or 631}",
                "-d", queue_name,
                "-o", "media=Letter",
                "-o", "sides=two-sided-long-edge",
                "-t", "The Morning Edition",
                pdf_file.name,
            ]
            completed = subprocess.run(command, capture_output=True, text=True, timeout=30)
        if completed.returncode != 0:
            detail = completed.stderr.strip() or completed.stdout.strip()
            raise RuntimeError(f"CUPS lp submission failed: {detail or 'unknown error'}")
        match = re.search(r"request id is ([^-]+)-(\d+)", completed.stdout)
        job_id = int(match.group(2)) if match else None
        return {"http_status": 200, "ipp_status": 0, "job_id": job_id}

    secure = True
    port = parsed.port or 631
    connection_type = http.client.HTTPSConnection if secure else http.client.HTTPConnection
    kwargs = {"context": ssl.create_default_context()} if secure else {}
    connection = connection_type(parsed.hostname, port, timeout=20, **kwargs)

    request_id = 1
    body = (
        b"\x02\x00"  # IPP 2.0
        + struct.pack(">H", 0x0002)  # Print-Job operation
        + struct.pack(">I", request_id)
        + b"\x01"  # operation attributes
        + _attribute(0x47, "attributes-charset", "utf-8")
        + _attribute(0x48, "attributes-natural-language", "en")
        + _attribute(0x45, "printer-uri", printer_uri)
        + _attribute(0x42, "requesting-user-name", os.getenv("IPP_USER", "morning-edition"))
        + _attribute(0x42, "job-name", "The Morning Edition")
        + _attribute(0x49, "document-format", "application/pdf")
        + b"\x02"  # job attributes
        + _attribute(0x44, "media", "Letter")
        + _attribute(0x44, "sides", "two-sided-long-edge")
        + b"\x03"  # end-of-attributes
        + pdf_bytes
    )
    try:
        path = parsed.path + (("?" + parsed.query) if parsed.query else "")
        connection.request("POST", path, body=body, headers={"Content-Type": "application/ipp", "Accept": "application/ipp"})
        response = connection.getresponse()
        result = response.read()
        if response.status < 200 or response.status >= 300:
            raise RuntimeError(f"Printer HTTP response was {response.status} {response.reason}")
        if len(result) < 8:
            raise RuntimeError("Printer returned an incomplete IPP response")
        ipp_status = struct.unpack_from(">H", result, 2)[0]
        if ipp_status >= 0x0100:
            raise RuntimeError(f"Printer rejected the IPP job (status 0x{ipp_status:04x})")
        return {"http_status": response.status, "ipp_status": ipp_status, "job_id": _read_job_id(result)}
    finally:
        connection.close()
