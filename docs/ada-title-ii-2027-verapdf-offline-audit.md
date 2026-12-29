# Passing All 106 ISO 14289-1 (PDF/UA-1) Rules Offline with veraPDF 1.30.4 Before the April 26, 2027 ADA Title II Deadline

Updated: 2026-12-29

Under the U.S. Department of Justice ADA Title II final rule (28 CFR Part 35), public entities serving populations of 50,000+ passed the April 24, 2026 deadline, while smaller public entities (under 50,000 population) and special district governments face the **April 26, 2027** compliance deadline for WCAG 2.1 Level AA—including public-facing PDFs. In parallel, the European Accessibility Act (EAA) already mandates accessible digital documents across EU member states.

Rather than relying on manual spot checks or uploading confidential municipal/financial PDFs to cloud checkers, engineering and accessibility teams can audit every document locally against all **106 ISO 14289-1 (PDF/UA-1) rules** using the open-source `veraPDF` validator.

## 1. Running a Zero-Cloud PDF/UA-1 Audit Locally

Install `veraPDF` (Java 17/21 runtime) and invoke the `ua1` profile directly:

```bash
verapdf --flavour ua1 --format mrr document.pdf > audit_report.xml
```

Inspect the `<validationReport>` node:
- `isCompliant="true"` confirms 0 failed rules across all 106 PDF/UA-1 machine-checkable clauses.
- `failedRules` and `failedChecks` pinpoint exact COS object IDs and clause numbers (for example `7.1-3`, `7.2-1`, `7.18.5-2`).

## 2. The Six Clauses That Fail Most Public-Sector PDFs

Across real-world municipal annual reports, board agendas, and public notices exported from office suites or design tools, six ISO 14289-1 clauses account for the majority of failures:

1. **Clause `7.1-3` / `7.1-10` — Missing PDF/UA Identifier & Document Title Metadata**:
   - The XMP metadata stream must declare `pdfuaid:part = 1` inside the `http://www.aiim.org/pdfua/ns/id/` namespace.
   - `dc:title` must be populated in XMP, and `/ViewerPreferences << /DisplayDocTitle true >>` must be set in the PDF catalog.
2. **Clause `7.2-1` — Unmarked Content Outside Structure Tree**:
   - Every visible page stream operator (`BT ... ET`, vector paths, XObject images) must either belong to a tagged structure element (`/MCID`) or be explicitly marked as `/Artifact`. Decorative rules, page borders, and running footers left unmarked trigger hundreds of failures.
3. **Clause `7.2-34` / `7.4.2-1` — Broken Heading Hierarchy & Missing Document Language**:
   - Catalog `/Lang` must contain a valid BCP 47 tag (e.g. `en-US`, `de-DE`).
   - Heading levels (`H1` -> `H2` -> `H3`) cannot skip levels (e.g. jumping directly from `H1` to `H4`) and must map properly through `/RoleMap` if custom styles are used.
4. **Clause `7.3-1` — Figures Missing Alternative Descriptions (`/Alt`)**:
   - Every `/Figure` structure element must carry a non-empty `/Alt` attribute (or be re-tagged as `/Artifact` if purely decorative).
5. **Clause `7.5-1` / `7.5-2` — Tables Without Semantic Header Cells (`/TH`) and Scope**:
   - Data tables must distinguish `<TH>` from `<TD>`, with `/Scope` (`Column` or `Row`) or explicit `/Headers` IDs for multi-level financial tables.
6. **Clause `7.18.5-2` — Link Annotations Missing `/Contents` or Parent Struct Element**:
   - Every `/Link` annotation must live inside a `<Link>` structure element, have a `/StructParent` entry indexed in the `/ParentTree`, and include `/Contents` descriptive text.

## 3. Automating Regression Checks in CI/CD

Wrap `veraPDF` with a lightweight CLI wrapper that outputs structured JSON and returns non-zero exit codes whenever `failedRules > 0` so no inaccessible PDF reaches production web directories:

```bash
pip install -e .
python pdfua_audit.py --pdf ./public/annual-report.pdf --json
```

An open-source MIT CLI & MCP wrapper (`pdfua-audit`) that parses `veraPDF` MRR reports and flags common ADA Title II / PDF/UA-1 blockers is maintained at https://github.com/valerlabs/pdfua-audit (remediation showcase & sample verified outputs: https://pdfua-valerlabs.vercel.app/).
