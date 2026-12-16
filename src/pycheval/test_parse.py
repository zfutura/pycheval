from collections.abc import Callable
from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import Final
from xml.etree import ElementTree as ET

import pytest

from pycheval.const import NS_RAM

from .exc import NotFacturXError, UnsupportedProfileError, XMLParseError
from .generate import generate_xml
from .model import (
    EN16931Invoice,
    EN16931LineItem,
    LineAllowance,
    MinimumInvoice,
    PaymentMeans,
)
from .money import Money
from .parse import parse_xml
from .test_data import (
    basic_einfach,
    basic_gross_price,
    basic_wl_einfach,
    basic_wl_preceding_invoice,
    en16931_billing_period,
    en16931_einfach,
    en16931_rechnungskorrektur,
    minimum_rechnung,
)
from .type_codes import PaymentMeansCode

TEST_DATA_PATH: Final = Path(__file__).parent / "test_data"


def test_parse_invalid_xml() -> None:
    with pytest.raises(XMLParseError):
        parse_xml("invalid xml")


def test_parse_wrong_root_element() -> None:
    xml = """<?xml version="1.0" encoding="UTF-8"?><CrossIndustryInvoice/>"""
    with pytest.raises(NotFacturXError):
        parse_xml(xml)


def test_parse_missing_profile_element() -> None:
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<rsm:CrossIndustryInvoice xmlns:rsm="urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100" xmlns:qdt="urn:un:unece:uncefact:data:standard:QualifiedDataType:100" xmlns:ram="urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:udt="urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100">
  <rsm:ExchangedDocumentContext>
    <ram:GuidelineSpecifiedDocumentContextParameter/>
  </rsm:ExchangedDocumentContext>
</rsm:CrossIndustryInvoice>
"""  # noqa: E501
    with pytest.raises(NotFacturXError):
        parse_xml(xml)


def test_parse_empty_profile_id() -> None:
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<rsm:CrossIndustryInvoice xmlns:rsm="urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100" xmlns:qdt="urn:un:unece:uncefact:data:standard:QualifiedDataType:100" xmlns:ram="urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:udt="urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100">
  <rsm:ExchangedDocumentContext>
    <ram:GuidelineSpecifiedDocumentContextParameter>
        <ram:ID/>
    </ram:GuidelineSpecifiedDocumentContextParameter>
  </rsm:ExchangedDocumentContext>
</rsm:CrossIndustryInvoice>
"""  # noqa: E501
    with pytest.raises(UnsupportedProfileError):
        parse_xml(xml)


def test_parse_unknown_profile() -> None:
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<rsm:CrossIndustryInvoice xmlns:rsm="urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100" xmlns:qdt="urn:un:unece:uncefact:data:standard:QualifiedDataType:100" xmlns:ram="urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:udt="urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100">
  <rsm:ExchangedDocumentContext>
    <ram:GuidelineSpecifiedDocumentContextParameter>
        <ram:ID>urn:unknown</ram:ID>
    </ram:GuidelineSpecifiedDocumentContextParameter>
  </rsm:ExchangedDocumentContext>
</rsm:CrossIndustryInvoice>
"""  # noqa: E501
    with pytest.raises(UnsupportedProfileError):
        parse_xml(xml)


@pytest.mark.parametrize(
    "filename, expected",
    [
        ("MINIMUM_Rechnung.xml", minimum_rechnung),
        ("BASIC-WL_Einfach.xml", basic_wl_einfach),
        ("BASIC-WL_Preceding_Invoice.xml", basic_wl_preceding_invoice),
        ("BASIC_Einfach.xml", basic_einfach),
        ("EN16931_Einfach.xml", en16931_einfach),
        ("EN16931_Rechnungskorrektur.xml", en16931_rechnungskorrektur),
        ("EN16931_Billing_Period.xml", en16931_billing_period),
    ],
)
def test_parse_invoice(
    filename: str, expected: Callable[[], MinimumInvoice]
) -> None:
    parsed_invoice = parse_xml(TEST_DATA_PATH / filename)
    expected_invoice = expected()
    assert parsed_invoice == expected_invoice


@pytest.mark.parametrize(
    ("filename", "expected"),
    [
        ("MINIMUM_Rechnung.xml", minimum_rechnung),
        ("BASIC-WL_Preceding_Invoice.xml", basic_wl_preceding_invoice),
    ],
)
def test_parse_empty_header_trade_delivery(
    filename: str, expected: Callable[[], MinimumInvoice]
) -> None:
    invoice = parse_xml(TEST_DATA_PATH / filename)
    assert invoice == expected()


@pytest.mark.parametrize(
    ("filename", "expected"),
    [
        ("MINIMUM_Rechnung.xml", minimum_rechnung),
        ("BASIC-WL_Preceding_Invoice.xml", basic_wl_preceding_invoice),
    ],
)
def test_parse_missing_header_trade_delivery(
    filename: str, expected: Callable[[], MinimumInvoice]
) -> None:
    root = ET.parse(TEST_DATA_PATH / filename).getroot()
    transaction_el = root.find(
        ".//ram:ApplicableHeaderTradeDelivery/..", namespaces={"ram": NS_RAM}
    )
    assert transaction_el is not None
    delivery_el = transaction_el.find(
        "./ram:ApplicableHeaderTradeDelivery", namespaces={"ram": NS_RAM}
    )
    assert delivery_el is not None
    transaction_el.remove(delivery_el)

    invoice = parse_xml(ET.tostring(root, encoding="unicode"))
    assert invoice == expected()


@pytest.mark.parametrize(
    "email", ["mailto:test@example.com", "test@example.com"]
)
def test_normalize_email(email: str) -> None:
    root = ET.parse(TEST_DATA_PATH / "BASIC-WL_Einfach.xml").getroot()
    buyer_el = root.find(".//ram:BuyerTradeParty", namespaces={"ram": NS_RAM})
    assert buyer_el is not None
    comm_el = ET.SubElement(buyer_el, "ram:URIUniversalCommunication")
    ET.SubElement(comm_el, "ram:URIID", schemeID="EM").text = email

    invoice = parse_xml(ET.tostring(root, encoding="unicode"))
    assert invoice.buyer.email == "test@example.com"


@pytest.mark.parametrize(
    "type_code",
    [
        PaymentMeansCode.CREDIT_CARD_PAYMENT,
        PaymentMeansCode.ONLINE_PAYMENT_SERVICE,
    ],
)
def test_parse_payment_means_code(type_code: PaymentMeansCode) -> None:
    invoice = replace(
        en16931_einfach(), payment_means=[PaymentMeans(type_code)]
    )
    parsed_invoice = parse_xml(generate_xml(invoice))
    assert isinstance(parsed_invoice, EN16931Invoice)
    assert parsed_invoice.payment_means == [PaymentMeans(type_code)]


def test_parse_tax_point_date_none() -> None:
    invoice = parse_xml(TEST_DATA_PATH / "EN16931_Einfach.xml")
    assert isinstance(invoice, EN16931Invoice)
    assert len(invoice.tax) == 2
    assert all(tax.tax_point_date is None for tax in invoice.tax)


def test_parse_tax_point_date_as_date_string() -> None:
    invoice = parse_xml(TEST_DATA_PATH / "EN16931_Einfach_TaxDate.xml")
    assert isinstance(invoice, EN16931Invoice)
    assert len(invoice.tax) == 2
    assert all(tax.tax_point_date == date(2018, 3, 1) for tax in invoice.tax)


def test_parse_line_gross_price_allowance() -> None:
    invoice = parse_xml(TEST_DATA_PATH / "EN16931_Rechnungskorrektur.xml")
    assert isinstance(invoice, EN16931Invoice)
    line_item = invoice.line_items[1]
    assert isinstance(line_item, EN16931LineItem)
    assert line_item.gross_allowance_or_charge == LineAllowance(
        Money("0.05", "EUR")
    )


def test_parse_basic_gross_price() -> None:
    invoice = basic_gross_price()
    assert parse_xml(generate_xml(invoice)) == invoice
