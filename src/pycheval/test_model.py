import datetime
from decimal import Decimal

import pytest

from .exc import ModelError
from .model import (
    BasicWLInvoice,
    LineAllowance,
    LineItem,
    MinimumInvoice,
    PostalAddress,
    Tax,
    TradeParty,
)
from .money import Money
from .quantities import QuantityCode
from .type_codes import DocumentTypeCode, TaxCategoryCode


class TestValidateMinimumInvoices:
    def test_seller_must_have_tax_registration(self) -> None:
        _minimum_invoice(seller=_seller(vat_id="DE123456789"))
        with pytest.raises(ModelError):
            _minimum_invoice(seller=_seller(vat_id=None))


class TestValidateBasicWLInvoices:
    def test_seller_must_have_tax_registration(self) -> None:
        _basic_wl_invoice(seller=_seller(vat_id="DE123456789"))
        with pytest.raises(ModelError):
            _basic_wl_invoice(seller=_seller(vat_id=None))
        # If there is a seller tax representative, the seller may not have a
        # tax registration.
        _basic_wl_invoice(
            seller=_seller(vat_id=None),
            seller_tax_representative=_seller_tax_representative(),
        )


class TestLineItemGrossPrice:
    def test_allowance_requires_gross_price(self) -> None:
        _line_item(
            gross_unit_price=(Money("10.00", "EUR"), None),
            gross_allowance_or_charge=LineAllowance(Money("0.10", "EUR")),
        )
        with pytest.raises(ModelError):
            _line_item(
                gross_allowance_or_charge=LineAllowance(Money("0.10", "EUR"))
            )


class TestTaxCalculatedAmount:
    @pytest.mark.parametrize(
        "basis, calculated",
        [
            ("839.49", "159.50"),  # exact
            ("839.49", "159.51"),  # EUR 999.00 gross, no exact split exists
            ("839.50", "159.50"),  # also EUR 999.00 gross
            ("-839.49", "-159.51"),
        ],
    )
    def test_rounding_difference_is_accepted(
        self, basis: str, calculated: str
    ) -> None:
        tax = Tax(
            calculated_amount=Money(calculated, "EUR"),
            basis_amount=Money(basis, "EUR"),
            rate_percent=Decimal(19),
        )
        assert tax.calculated_amount == Money(calculated, "EUR")

    @pytest.mark.parametrize(
        "calculated, currency",
        [
            ("159.48", "EUR"),
            ("159.52", "EUR"),
            ("-159.50", "EUR"),
            ("0.00", "EUR"),
            ("159.50", "USD"),
        ],
    )
    def test_wrong_amount_is_rejected(
        self, calculated: str, currency: str
    ) -> None:
        with pytest.raises(ModelError, match="does not match"):
            Tax(
                calculated_amount=Money(calculated, currency),
                basis_amount=Money("839.49", "EUR"),
                rate_percent=Decimal(19),
            )

    @pytest.mark.parametrize("calculated", ["0.01", "-0.01"])
    def test_zero_rate_allows_no_difference(self, calculated: str) -> None:
        with pytest.raises(ModelError, match="does not match"):
            Tax(
                calculated_amount=Money(calculated, "EUR"),
                basis_amount=Money("100.00", "EUR"),
                rate_percent=Decimal(0),
                category_code=TaxCategoryCode.EXEMPT,
            )


def _minimum_invoice(*, seller: TradeParty | None = None) -> MinimumInvoice:
    if seller is None:
        seller = _seller()
    return MinimumInvoice(
        invoice_number="INV-12345",
        type_code=DocumentTypeCode.INVOICE,
        invoice_date=datetime.date(2023, 10, 1),
        seller=seller,
        buyer=_buyer(),
        currency_code="EUR",
        tax_basis_total_amount=Money("1000.00", "EUR"),
        tax_total_amounts=[Money("200.00", "EUR")],
        grand_total_amount=Money("1200.00", "EUR"),
        due_payable_amount=Money("1200.00", "EUR"),
    )


def _basic_wl_invoice(
    *,
    seller: TradeParty | None = None,
    seller_tax_representative: TradeParty | None = None,
) -> BasicWLInvoice:
    if seller is None:
        seller = _seller()
    return BasicWLInvoice(
        invoice_number="INV-12345",
        type_code=DocumentTypeCode.INVOICE,
        invoice_date=datetime.date(2023, 10, 1),
        seller=seller,
        buyer=_buyer(),
        currency_code="EUR",
        tax_basis_total_amount=Money("1000.00", "EUR"),
        tax_total_amounts=[Money("200.00", "EUR")],
        grand_total_amount=Money("1200.00", "EUR"),
        due_payable_amount=Money("1200.00", "EUR"),
        line_total_amount=Money("1000.00", "EUR"),
        tax=[_tax()],
        seller_tax_representative=seller_tax_representative,
    )


def _seller(*, vat_id: str | None = "DE123456789") -> TradeParty:
    return TradeParty(name="Test Seller", address=_address(), vat_id=vat_id)


def _buyer() -> TradeParty:
    return TradeParty(name="Test Buyer", address=_address())


def _seller_tax_representative() -> TradeParty:
    return TradeParty(
        name="Test Party", address=_address(), vat_id="DE987654321"
    )


def _address() -> PostalAddress:
    return PostalAddress(country_code="DE")


def _tax() -> Tax:
    return Tax(
        calculated_amount=Money("200.00", "EUR"),
        basis_amount=Money("1000.00", "EUR"),
        rate_percent=Decimal("20.00"),
    )


def _line_item(
    *,
    gross_unit_price: tuple[Money, None] | None = None,
    gross_allowance_or_charge: LineAllowance | None = None,
) -> LineItem:
    return LineItem(
        "1",
        "Test Item",
        Money("9.90", "EUR"),
        (Decimal(1), QuantityCode.PIECE),
        Money("9.90", "EUR"),
        Decimal(19),
        gross_unit_price=gross_unit_price,
        gross_allowance_or_charge=gross_allowance_or_charge,
    )
