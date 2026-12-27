from dataclasses import replace

from .format import format_invoice_as_text
from .test_data import basic_wl_einfach


def test_receiver_accounting_id_without_despatch_advice() -> None:
    invoice = replace(basic_wl_einfach(), receiver_accounting_ids=["4711"])
    assert invoice.despatch_advice_id is None
    text = format_invoice_as_text(invoice)
    assert "Receiver Accounting ID: 4711" in text
