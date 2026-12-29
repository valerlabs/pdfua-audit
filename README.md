# pdfua-audit

> Need turnkey offline ISO 14289-1 (PDF/UA-1) remediation verified by veraPDF 1.30.4? Visit our compliance desk: https://valerlabs.github.io/pdfua-compliance/


Fast, offline-first CLI & MCP pre-audit tool for **PDF/UA-1 (ISO 14289-1)**, **ADA Title II**, and **EU EAA (EN 301 549)** document accessibility compliance.

Scan a local PDF, a folder of PDFs, or any public webpage's downloadable PDFs in seconds to detect structural blockers that break screen readers:

- Missing `/MarkInfo /Marked true` (untagged PDFs)
- Missing `/StructTreeRoot` (no logical reading order or heading hierarchy)
- Missing document-level `/Lang` attribute
- Missing `/ViewerPreferences /DisplayDocTitle` or XMP `dc:title`
- Missing PDF/UA XMP identifier (`pdfuaid:part`)
- Tagged `/Figure` elements without `/Alt` text (or embedded images inside untagged documents)
- Un-OCRed image-only scanned pages (WCAG 1.4.5)

> Note: `pdfua-audit` is a fast structural pre-checker for developers, agencies, and CI/CD pipelines. Final conformance sign-off should always be verified against [veraPDF](https://verapdf.org/) and assistive technology testing (NVDA / JAWS / VoiceOver).

## Quick Start

```bash
pip install pikepdf pymupdf
python3 pdfua_audit.py ./brochure.pdf
python3 pdfua_audit.py ./docs-folder/ --json
python3 pdfua_audit.py https://example.org/resources --max-pdfs 5
```

## Use as an MCP Server (Claude Code / Cursor / Antigravity)

Add the zero-dependency stdio MCP server to your MCP client config so your AI agent can automatically pre-audit local PDFs or public webpage PDF links:

```json
{
  "mcpServers": {
    "pdfua-audit": {
      "command": "python3",
      "args": ["/path/to/pdfua-audit/mcp_server.py"]
    }
  }
}
```

Exposed tools:
- `audit_local_pdf(path)` — Pre-audit a local PDF file for PDF/UA-1 / ADA Title II / EU EAA blockers.
- `audit_webpage_pdfs(url, max_pdfs)` — Discover and pre-audit downloadable PDF links on a public webpage.

## Example Output

```text
[FAIL (3 critical, 4 high)] ./sample_untagged.pdf (1p, 1 imgs)
  - [CRITICAL] ISO-14289-1:7.1: Not marked as Tagged PDF (/MarkInfo /Marked missing or false)
  - [CRITICAL] ISO-14289-1:7.1: Missing /StructTreeRoot (no semantic reading order for screen readers)
  - [CRITICAL] ISO-14289-1:7.2: Missing document-level /Lang attribute
  - [HIGH] ISO-14289-1:7.1: ViewerPreferences /DisplayDocTitle not set to true
  - [HIGH] ISO-14289-1:7.1: Missing XMP/DocInfo document title
  - [HIGH] ISO-14289-1:6.2: Missing PDF/UA XMP identifier (pdfuaid:part)
  - [HIGH] ISO-14289-1:7.3: 1 embedded image(s) in an untagged PDF (0 Alt text)
```

## Need 48-Hour Full PDF/UA-1 Remediation?

If your agency or organization has a backlog of untagged PDFs for **ADA Title II** or **EU EAA** deadlines, **Valer Labs** offers fixed-rate white-label remediation verified to **0 errors in veraPDF (ISO 14289-1)**:

- **Starter Remediation Pack (up to 20 pages, 48h delivery):** `$150 USD` one-time — [Order via Stripe Checkout](https://buy.stripe.com/14AeVegpL3nL1t1cyPeAg01)
- **Bulk / Agency Wholesale Rates:** `$5/page` (standard text) · `$9/page` (complex tables/charts) · `$350` (50-page pack)
- **Inquiries & Custom Invoices:** `work@valerlabs.com`

## License

MIT License — Copyright (c) 2026 Valer Labs.

## Technical Guide

- [Passing All 106 ISO 14289-1 (PDF/UA-1) Rules Offline with veraPDF 1.30.4](docs/ada-title-ii-2027-verapdf-offline-audit.md)
