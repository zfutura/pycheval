# Changelog for PyCheval

PyCheval adheres to [semantic versioning](https://semver.org/).

## Unreleased

### Changed

- For non-zero rates, accept a difference of up to 0.01 between the calculated
  amount of a `Tax` and the rounded product of its basis amount and rate. Some
  gross amounts have no split into net and tax without such a difference.

## 0.4.1 – 2026-12-16

### Changed

- Support Factur-X 1.10/ZUGFeRD 2.6.
- `ram:ApplicableHeaderTradeDelivery` is now optional in all profiles. Invoices
  without this element can now be parsed. Generated invoices still include it
  for compatibility with older Factur-X versions.

### Fixed

- Raise a `PDFParseError` on some invalid PDFs.
- Fix `extract_facturx_from_pdf()` hanging when the first embedded file
  in the PDF is not the Factur-X XML file.
- Fix `embed_invoice_in_pdf()` and `embed_facturx_file_in_pdf()` marking
  the wrong attachment as the Factur-X file if the PDF already contained
  attachments with names sorting after `factur-x.xml`.

## 0.4.0 – 2026-11-16

### Added

- Support Python 3.15.
- Add `PaymentMeansCode` members `CREDIT_CARD_PAYMENT` (`54`) and
  `ONLINE_PAYMENT_SERVICE` (`68`). Invoices using these codes could be
  generated, but not parsed.
- Add `PaymentMeansCode.BANK_CARD` as an alias for code `48`, which
  UNTDID 4461 calls "Bank card".
- Support gross prices and price allowances in BASIC profile line items.
  The `gross_unit_price` and `gross_allowance_or_charge` fields moved from
  `EN16931LineItem` to `LineItem`. Previously, parsing BASIC invoices with
  a `GrossPriceProductTradePrice` element failed.
- Add an `indent` option to `generate_xml()`.

### Changed

- Depend on pypdf `>=7.0.1,<8`.
- Strip `mailto:` prefix from email addresses when parsing XML.

### Fixed

- `embed_invoice_in_pdf()` and `embed_facturx_file_in_pdf()` produced
  invalid XMP metadata when the input PDF already declared PDF/A extension
  schemas, as PDF/A-3 files written by Typst do. The Factur-X schema is now
  added to the existing schema list instead of a second
  `pdfaExtension:schemas` property.
  Contributed by Philipp Lütje.
- Remove extra `mailto:` prefix from email addresses when generating XML.
  Reported by Hylke van Dijk.
- Fix `Tax.tax_point_date` generating and expecting a `udt:DateTimeString`
  element instead of a `udt:DateString` element.
  Reported by Michal Čihař.
- Fix parsing `FormattedIssueDateTime` elements, which use a
  `qdt:DateTimeString` element instead of `udt:DateTimeString`.
- Fix parsing allowances and charges, which expected a `ram:Indicator`
  element instead of `udt:Indicator` in `ChargeIndicator`.
- Fix `EN16931LineItem.gross_allowance_or_charge` always being `None`
  when parsing XML.
- Fix parsing `ShipToTradeParty` elements without a `Name` element.

## 0.3.3 – 2026-02-14

### Fixed

- Don't generate empty trade party fields.
- `Money` instances now compare equal if the amounts are numerically equal,
  even if they have different numbers of decimal places. Reported by
  Michal Čihař.
- Use commercial rounding in `Money` class. Contributed by Jason Schuehlein.

## 0.3.2 – 2026-02-13

### Added

- Add `TextSubjectCode` `PRICE_CONDITIONS` (`AAK`).

### Fixed

- Don't generate empty `ram:PostalTradeAddress` fields.
- Use `qdt:DateTimeString` instead of `udt:DateTimeString` for the issue date
  of preceding invoices.

## 0.3.1 – 2026-02-13

### Added

- Add `QuantityCode`s `WEEK` (`WEE`), `MONTH` (`MON`), and `YEAR` (`ANN`).

## 0.3.0 – 2025-10-22

### Changed

- Change `sepa_reference` field in `BasicWLInvoice` to
  `seller_sepa_creditor_id` to better reflect its purpose.

### Fixed

- Fix PDF embedding logic.

## 0.2.2 – 2025-10-17

### Changed

- Improve debugging information when embedding Factur-X files in PDFs.

### Fixed

- BASIC and EN16931 invoices did not validate all fields correctly.
- Don't crash when embedding a Factur-X file in a PDF that already has
  an embedded file.

## 0.2.1 – 2025-10-16

### Changed

- Use PEP 735 dependency groups for development dependencies.
- Bump `pypdf` dependency to `>= 6.1.1, < 7`.

## 0.2.0 – 2025-07-26

### Added

- Add `embed_facturx_file_in_pdf` and `embed_invoice_in_pdf` functions.
- Export enum `FileRelationship` from top-level module.

### Changed

- Rename `generate` to `generate_xml`.
- The source distribution now includes compiled `.mo` files.

### Fixed

- Trade parties can have a maximum of one trade contact. Replace
  `TradeParty.contacts` with `TradeParty.contact`.
- Fix element name `AttachmentBinaryObject` in generated XML.
- Validate that the seller has a tax registration number.
- Validate that the tax amounts match.
- Validate that each line charge has a reason code or reason text.
- `ProductClassification` now requires a `listID` attribute.
- Validate the MIME type of attachments.

## 0.1.0 – 2025-05-07

Initial release.
