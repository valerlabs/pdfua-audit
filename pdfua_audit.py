#!/usr/bin/env python3
"""
pdfua-audit: Lightweight PDF/UA-1 & WCAG 2.2 AA pre-audit CLI for ADA Title II and EU EAA compliance.
Scans local PDF files, directories, or public webpage PDF links and reports critical structural
accessibility blockers (missing /StructTreeRoot, /MarkInfo, /Lang, /DisplayDocTitle, XMP pdfuaid,
missing Figure /Alt text, and un-OCRed scanned pages).
"""
import argparse
import json
import pathlib
import re
import ssl
import sys
import tempfile
import urllib.parse
import urllib.request
import pikepdf
import fitz

__version__ = "0.1.0"

REMEDIATION_FOOTER = (
    "Need zero-error veraPDF (ISO 14289-1 / PDF/UA-1) remediation in 48h?\n"
    "Valer Labs Accessibility Desk — Starter Pack (up to 20 pages, $150 one-time): "
    "https://buy.stripe.com/14AeVegpL3nL1t1cyPeAg01\n"
    "Bulk / agency white-label pricing ($5-$9/page): work@valerlabs.com"
)


def _walk_struct(node, tag_counts: dict, missing_alt: int, depth: int = 0) -> int:
    if depth > 40 or not isinstance(node, pikepdf.Dictionary):
        return missing_alt
    s = str(node.get("/S", ""))
    if s:
        tag_counts[s] = tag_counts.get(s, 0) + 1
        if s == "/Figure":
            alt = node.get("/Alt")
            actual = node.get("/ActualText")
            if not (alt and str(alt).strip()) and not (actual and str(actual).strip()):
                missing_alt += 1
    kids = node.get("/K")
    if isinstance(kids, pikepdf.Array):
        for k in kids:
            missing_alt = _walk_struct(k, tag_counts, missing_alt, depth + 1)
    elif isinstance(kids, pikepdf.Dictionary):
        missing_alt = _walk_struct(kids, tag_counts, missing_alt, depth + 1)
    return missing_alt


def audit_pdf_file(pdf_path: pathlib.Path, source_label: str = "") -> dict:
    issues = []
    passed = []
    tag_counts = {}
    missing_alt = 0

    with pikepdf.open(pdf_path) as pdf:
        root = pdf.Root
        num_pages = len(pdf.pages)

        mark_info = root.get("/MarkInfo")
        if mark_info and mark_info.get("/Marked") is True:
            passed.append("MarkInfo.Marked=true")
        else:
            issues.append({"rule": "ISO-14289-1:7.1", "severity": "CRITICAL", "message": "Not marked as Tagged PDF (/MarkInfo /Marked missing or false)"})

        struct_root = root.get("/StructTreeRoot")
        if struct_root is not None:
            passed.append("StructTreeRoot present")
            missing_alt = _walk_struct(struct_root, tag_counts, 0)
        else:
            issues.append({"rule": "ISO-14289-1:7.1", "severity": "CRITICAL", "message": "Missing /StructTreeRoot (no semantic reading order for screen readers)"})

        lang = root.get("/Lang")
        if lang and str(lang).strip():
            passed.append(f"Lang={str(lang)}")
        else:
            issues.append({"rule": "ISO-14289-1:7.2", "severity": "CRITICAL", "message": "Missing document-level /Lang attribute"})

        vp = root.get("/ViewerPreferences")
        if vp and vp.get("/DisplayDocTitle") is True:
            passed.append("ViewerPreferences.DisplayDocTitle=true")
        else:
            issues.append({"rule": "ISO-14289-1:7.1", "severity": "HIGH", "message": "ViewerPreferences /DisplayDocTitle not set to true"})

        doc_title = ""
        has_pdfuaid = False
        try:
            with pdf.open_metadata() as meta:
                doc_title = str(meta.get("dc:title", "") or "").strip()
                has_pdfuaid = "pdfuaid:part" in str(meta)
        except Exception:
            pass
        if not doc_title and pdf.docinfo and pdf.docinfo.get("/Title"):
            doc_title = str(pdf.docinfo.get("/Title")).strip()

        if doc_title:
            passed.append("Document title present")
        else:
            issues.append({"rule": "ISO-14289-1:7.1", "severity": "HIGH", "message": "Missing XMP/DocInfo document title"})

        if has_pdfuaid:
            passed.append("XMP pdfuaid:part present")
        else:
            issues.append({"rule": "ISO-14289-1:6.2", "severity": "HIGH", "message": "Missing PDF/UA XMP identifier (pdfuaid:part)"})

        if missing_alt > 0:
            issues.append({"rule": "ISO-14289-1:7.3", "severity": "HIGH", "message": f"{missing_alt} tagged Figure(s) missing /Alt text"})

    doc = fitz.open(pdf_path)
    scanned_pages = []
    total_images = 0
    for idx, page in enumerate(doc, 1):
        txt = page.get_text("text").strip()
        imgs = page.get_images(full=True)
        total_images += len(imgs)
        if len(txt) < 10 and len(imgs) > 0:
            scanned_pages.append(idx)
    doc.close()

    if scanned_pages:
        issues.append({"rule": "WCAG-1.4.5", "severity": "CRITICAL", "message": f"{len(scanned_pages)} image-only/un-OCRed page(s): {scanned_pages[:10]}"})
    if total_images > 0 and struct_root is None:
        issues.append({"rule": "ISO-14289-1:7.3", "severity": "HIGH", "message": f"{total_images} embedded image(s) in an untagged PDF (0 Alt text)"})

    return {
        "source": source_label or str(pdf_path),
        "pages": num_pages,
        "embedded_images": total_images,
        "precheck_pass": len(issues) == 0,
        "critical": sum(1 for x in issues if x["severity"] == "CRITICAL"),
        "high": sum(1 for x in issues if x["severity"] == "HIGH"),
        "passed_checks": passed,
        "issues": issues,
        "top_tags": dict(sorted(tag_counts.items(), key=lambda kv: -kv[1])[:10]),
    }


def scan_webpage_pdfs(page_url: str, max_pdfs: int = 5) -> list[dict]:
    ctx = ssl.create_default_context()
    req = urllib.request.Request(page_url, headers={"User-Agent": f"pdfua-audit/{__version__}"})
    with urllib.request.urlopen(req, timeout=12, context=ctx) as r:
        html = r.read(250000).decode("utf-8", errors="ignore")
        base = r.geturl()

    raw_links = re.findall(r'href=["\']([^"\']+\.pdf(?:\?[^"\']*)?)["\']', html, re.I)
    pdf_urls = []
    seen = set()
    for lk in raw_links:
        full = urllib.parse.urljoin(base, lk)
        if full not in seen:
            seen.add(full)
            pdf_urls.append(full)
        if len(pdf_urls) >= max_pdfs:
            break

    results = []
    with tempfile.TemporaryDirectory() as td:
        for idx, pu in enumerate(pdf_urls, 1):
            try:
                preq = urllib.request.Request(pu, headers={"User-Agent": f"pdfua-audit/{__version__}"})
                with urllib.request.urlopen(preq, timeout=15, context=ctx) as pr:
                    data = pr.read(15 * 1024 * 1024)
                tmp = pathlib.Path(td) / f"doc_{idx}.pdf"
                tmp.write_bytes(data)
                results.append(audit_pdf_file(tmp, source_label=pu))
            except Exception as e:
                results.append({"source": pu, "error": f"{type(e).__name__}: {str(e)[:120]}"})
    return results


def main() -> int:
    ap = argparse.ArgumentParser(description="Pre-audit PDFs for PDF/UA-1, ADA Title II, and EU EAA accessibility compliance.")
    ap.add_argument("target", help="Local PDF file, directory of PDFs, or public https:// webpage URL to discover PDFs")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    ap.add_argument("--max-pdfs", type=int, default=5, help="Max PDFs to fetch when scanning a URL (default: 5)")
    args = ap.parse_args()

    results = []
    if args.target.startswith(("http://", "https://")):
        if args.target.lower().split("?")[0].endswith(".pdf"):
            ctx = ssl.create_default_context()
            req = urllib.request.Request(args.target, headers={"User-Agent": f"pdfua-audit/{__version__}"})
            with tempfile.TemporaryDirectory() as td:
                tmp = pathlib.Path(td) / "target.pdf"
                with urllib.request.urlopen(req, timeout=15, context=ctx) as r:
                    tmp.write_bytes(r.read(15 * 1024 * 1024))
                results.append(audit_pdf_file(tmp, source_label=args.target))
        else:
            results = scan_webpage_pdfs(args.target, max_pdfs=args.max_pdfs)
    else:
        p = pathlib.Path(args.target)
        if p.is_dir():
            for f in sorted(p.rglob("*.pdf")):
                results.append(audit_pdf_file(f))
        elif p.is_file():
            results.append(audit_pdf_file(p))
        else:
            print(f"Target not found: {args.target}", file=sys.stderr)
            return 2

    if args.json:
        print(json.dumps({"tool": "pdfua-audit", "version": __version__, "results": results, "remediation": REMEDIATION_FOOTER}, ensure_ascii=False, indent=2))
    else:
        failing = 0
        for r in results:
            if "error" in r:
                print(f"[ERR] {r['source']} -> {r['error']}")
                continue
            status = "PASS (precheck)" if r["precheck_pass"] else f"FAIL ({r['critical']} critical, {r['high']} high)"
            if not r["precheck_pass"]:
                failing += 1
            print(f"\n[{status}] {r['source']} ({r['pages']}p, {r['embedded_images']} imgs)")
            for iss in r["issues"]:
                print(f"  - [{iss['severity']}] {iss['rule']}: {iss['message']}")
        if failing > 0:
            print("\n" + "-" * 72)
            print(REMEDIATION_FOOTER)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
