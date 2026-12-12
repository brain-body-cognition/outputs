#!/usr/bin/env python3
"""Generate shanelindsay.github.io/publications.md from the single-source-of-truth Outputs catalogue."""

import argparse
import base64
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_JSON = ROOT / "data" / "backlist_papers.json"
CATALOG_JSON = ROOT / "catalog.json"
SITE_URL = "https://brain-body-cognition.github.io/outputs/"
PERSONAL_REPO = "shanelindsay/shanelindsay.github.io"
PERSONAL_PATH = "publications.md"
PERSONAL_BRANCH = "master"


def format_links(pairs: list[tuple[str, str]]) -> str:
    return ", ".join(f"[{label}]({url})" for label, url in pairs)


def format_backlist_item(e: dict) -> str:
    cite = e["cite_md"].rstrip(".")
    slug = e["slug"]
    has_pdf = (ROOT / slug / "paper.pdf").exists()
    links: list[tuple[str, str]] = []
    if e.get("status") == "preprint" and e.get("psyarxiv"):
        links.append(("PsyArXiv", e["psyarxiv"]))
    elif e.get("doi"):
        links.append(("DOI", f"https://doi.org/{e['doi']}"))
    elif e.get("psyarxiv"):
        links.append(("PsyArXiv", e["psyarxiv"]))
    elif e.get("paper_url"):
        links.append(("Paper", e["paper_url"]))
    links.append(("Abstract", f"{SITE_URL}{slug}/"))
    if has_pdf:
        links.append(("PDF", f"{SITE_URL}{slug}/paper.pdf"))
    if e.get("osf"):
        links.append(("OSF", e["osf"]))
    if e.get("code_url"):
        links.append(("GitHub", e["code_url"]))
    if e.get("zenodo_url"):
        links.append(("Zenodo", e["zenodo_url"]))
    acceptance = (f"Accepted at *{e['accepted_journal']}*. "
                  if e.get("accepted_journal") and e.get("status") == "preprint" else "")
    return f"{cite}. {acceptance}{format_links(links)}"


def format_working_paper(wp: dict) -> str:
    num = wp.get("number") or ""
    year = wp["year"]
    title = wp["title"]
    urls = wp.get("urls") or {}
    links: list[tuple[str, str]] = []
    if urls.get("html"):
        links.append(("Read", urls["html"]))
    if urls.get("pdf"):
        links.append(("PDF", urls["pdf"]))
    if urls.get("target_article"):
        links.append(("Target article", urls["target_article"]))
    if urls.get("explainer"):
        links.append(("phrenic Lab", urls["explainer"]))
    if urls.get("code"):
        links.append(("Code", urls["code"]))
    label = f"Working Paper {num}" if num else "Working Paper"
    return f"Lindsay, S. ({year}). {title}. *Brain, Body & Cognition {label}*. {format_links(links)}"


def build_publications_md() -> str:
    entries = json.loads(DATA_JSON.read_text("utf-8"))
    catalog = json.loads(CATALOG_JSON.read_text("utf-8"))

    published = sorted(
        [e for e in entries if e["status"] == "published"],
        key=lambda x: -int(x["year"]),
    )
    preprints = sorted(
        [e for e in entries if e["status"] == "preprint"],
        key=lambda x: -int(x["year"]),
    )
    working_papers = [p for p in catalog.get("papers", []) if p.get("status") == "working-paper"]

    lines = [
        "---",
        "layout: page",
        "title: Publications",
        "permalink: /publications/",
        "published: true",
        "---",
        "<!-- Generated from brain-body-cognition/outputs via scripts/sync_personal_publications.py -->",
        "",
        "[Google Scholar]({{ site.google_scholar_url }}), [Worktribe]({{ site.worktribe_url }}), [Research Outputs](https://brain-body-cognition.github.io/outputs/)",
        "",
    ]

    for e in published:
        lines.append(format_backlist_item(e))
        lines.append("")

    lines.extend(["## Preprints & under review", ""])
    for e in preprints:
        lines.append(format_backlist_item(e))
        lines.append("")

    lines.extend(["## Working papers & open web editions", ""])
    for wp in working_papers:
        lines.append(format_working_paper(wp))
        lines.append("")

    lines.extend([
        "## Software & data",
        "",
        "Lindsay, S. (2026). *phrenic: Mechanistic modelling and detection of human breathing across physiological sensors* [Computer software]. [phrenic Lab](https://brain-body-cognition.github.io/phrenic/), [Overview]({{ '/software/' | relative_url }}), [Documentation](https://brain-body-cognition.github.io/phrenic/docs/), [GitHub](https://github.com/brain-body-cognition/phrenic), [PyPI](https://pypi.org/project/phrenic/)",
        "",
        "Lindsay, S. (2026). *neuroresp: Open-source Python toolkit for measuring and modelling human breathing in neuroimaging and physiology* [Computer software]. Zenodo. [DOI](https://doi.org/10.5281/zenodo.24832244), [Overview]({{ '/software/' | relative_url }}), [Documentation](https://brain-body-cognition.github.io/neuroresp/), [PyPI](https://pypi.org/project/neuroresp/), [GitHub](https://github.com/brain-body-cognition/neuroresp)",
        "",
        "[HARP: Harmonised Archive of Respiratory Physiology](https://github.com/brain-body-cognition/harp), [Public dataset on Hugging Face](https://huggingface.co/datasets/brain-body-cognition/harp-public)",
        "",
        "[HERA: Harmonised Eye-tracking & Reading Archive]({{ '/software/#hera' | relative_url }}) (public release in preparation)",
        "",
    ])
    return chr(10).join(lines)


def push_to_personal_site(content: str, message: str) -> str:
    meta = json.loads(
        subprocess.check_output(
            ["gh", "api", f"repos/{PERSONAL_REPO}/contents/{PERSONAL_PATH}"],
            text=True,
        )
    )
    current = base64.b64decode(meta["content"]).decode("utf-8")
    if current == content:
        return "unchanged"
    payload = json.dumps({
        "message": message,
        "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
        "sha": meta["sha"],
        "branch": PERSONAL_BRANCH,
    })
    out = subprocess.check_output(
        ["gh", "api", "-X", "PUT", f"repos/{PERSONAL_REPO}/contents/{PERSONAL_PATH}", "--input", "-"],
        input=payload,
        text=True,
    )
    commit = json.loads(out)["commit"]
    return f"{commit['sha'][:7]} {commit['message']}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", type=Path, help="Write generated publications.md to a local path")
    parser.add_argument("--push", action="store_true", help="Push updated publications.md to shanelindsay/shanelindsay.github.io via gh api")
    parser.add_argument("--message", default="Sync publications.md from brain-body-cognition/outputs", help="Git commit message when using --push")
    args = parser.parse_args()

    md = build_publications_md()
    if args.write:
        args.write.write_text(md, encoding="utf-8")
        print(f"Wrote {args.write}")
    if args.push:
        result = push_to_personal_site(md, args.message)
        print(f"Personal site sync: {result}")
    if not args.write and not args.push:
        print(md)


if __name__ == "__main__":
    main()
