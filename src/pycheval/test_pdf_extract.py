from collections.abc import Mapping
from pathlib import Path

import pytest
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, NumberObject

from .exc import NoFacturXError, PDFParseError
from .generate import generate_xml
from .pdf_common import FileRelationship
from .pdf_embed import embed_invoice_in_pdf
from .pdf_extract import extract_facturx_from_pdf
from .test_data import en16931_einfach

_XMP = (
    '<?xpacket begin="﻿" id="W5M0MpCehiHzreSzNTczkc9d"?>'
    '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
    '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
    '<rdf:Description rdf:about=""/>'
    "</rdf:RDF></x:xmpmeta>"
    '<?xpacket end="r"?>'
)


def test_extract(tmp_path: Path) -> None:
    invoice = en16931_einfach()
    blank_path = _write_blank_pdf(tmp_path)
    pdf_path = tmp_path / "invoice.pdf"
    pdf_path.write_bytes(
        embed_invoice_in_pdf(
            blank_path, invoice, relationship=FileRelationship.SOURCE
        )
    )
    xml, relationship = extract_facturx_from_pdf(pdf_path)
    assert xml == generate_xml(invoice)
    assert relationship == FileRelationship.SOURCE


def test_extract__facturx_attachment_first(tmp_path: Path) -> None:
    invoice = en16931_einfach()
    blank_path = _write_blank_pdf(tmp_path, attachments={"zzz.txt": b"x"})
    pdf_path = tmp_path / "invoice.pdf"
    pdf_path.write_bytes(embed_invoice_in_pdf(blank_path, invoice))
    xml, _ = extract_facturx_from_pdf(pdf_path)
    assert xml == generate_xml(invoice)


def test_extract__other_attachment_first(tmp_path: Path) -> None:
    invoice = en16931_einfach()
    blank_path = _write_blank_pdf(tmp_path, attachments={"aaa.txt": b"x"})
    pdf_path = tmp_path / "invoice.pdf"
    pdf_path.write_bytes(embed_invoice_in_pdf(blank_path, invoice))
    xml, _ = extract_facturx_from_pdf(pdf_path)
    assert xml == generate_xml(invoice)


def test_extract__only_other_attachment(tmp_path: Path) -> None:
    pdf_path = _write_blank_pdf(tmp_path, attachments={"other.txt": b"x"})
    with pytest.raises(NoFacturXError):
        extract_facturx_from_pdf(pdf_path)


def test_extract__no_attachment(tmp_path: Path) -> None:
    pdf_path = _write_blank_pdf(tmp_path)
    with pytest.raises(NoFacturXError):
        extract_facturx_from_pdf(pdf_path)


def test_extract__names_not_an_array(tmp_path: Path) -> None:
    writer = PdfWriter()
    writer.add_blank_page(595, 842)
    writer.root_object[NameObject("/Names")] = DictionaryObject(
        {
            NameObject("/EmbeddedFiles"): DictionaryObject(
                {
                    NameObject("/Names"): NumberObject(42),
                }
            ),
        }
    )
    pdf_path = tmp_path / "invalid.pdf"
    writer.write(pdf_path)
    with pytest.raises(PDFParseError):
        extract_facturx_from_pdf(pdf_path)


def _write_blank_pdf(
    tmp_path: Path, *, attachments: Mapping[str, bytes] = {}
) -> Path:
    writer = PdfWriter()
    writer.add_blank_page(595, 842)
    for name, data in attachments.items():
        writer.add_attachment(name, data)
    writer.xmp_metadata = _XMP.encode("utf-8")
    path = tmp_path / "blank.pdf"
    writer.write(path)
    return path
