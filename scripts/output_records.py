"""Zenodo-inspired resource types and non-publication record pages."""

import html
import json

RESOURCE_TYPES = {
    "publication": "Publications",
    "dataset": "Datasets",
    "software": "Software",
    "presentation": "Presentations",
    "interactive": "Interactive resources",
    "other": "Other",
}
TYPE_NAMES = {
    "publication": "Publication",
    "dataset": "Dataset",
    "software": "Software",
    "presentation": "Presentation",
    "interactive": "Interactive resource",
    "other": "Other",
}


def build_output_items(root, site_url):
    records = json.loads((root / "data" / "other_outputs.json").read_text("utf-8"))
    items = []
    for rec in records:
        assert rec["resource_type"] in RESOURCE_TYPES and rec["resource_type"] != "publication"
        if rec["resource_type"] == "software":
            item = {
                **rec, "slug": rec["id"], "edition": "resource-record",
                "status": None, "peer_reviewed": None, "status_label": None,
                "type_label": TYPE_NAMES["software"],
                "meta_line": f"Software, {rec['year']} · v{rec['version']}",
                "authors_display": ", ".join(rec["authors"]),
                "summary_html": html.escape(rec["summary"]),
                "summary_plain": rec["summary"], "abstract": rec["description"],
            }
            directory = root / item["slug"]
            directory.mkdir(exist_ok=True)
            (directory / "index.html").write_text(render_software(item), "utf-8")
            items.append(item)
            continue
        repository = rec["source_repository"]
        pin = rec["source_commit"]
        prefix = f"{repository}/blob/{pin}/"
        urls = {
            "html": f"{site_url}{rec['id']}/",
            "source": f"{repository}/tree/{pin}",
            "data": prefix + rec["files"][0]["path"],
        }
        raw_prefix = repository.replace("github.com", "raw.githubusercontent.com") + f"/{pin}/"
        urls["download"] = raw_prefix + rec["files"][0]["path"]
        item = {
            **rec, "slug": rec["id"], "edition": "resource-record",
            "date": rec.get("date", str(rec["year"])), "status": None, "peer_reviewed": None,
            "status_label": None, "type_label": TYPE_NAMES[rec["resource_type"]],
            "meta_line": f"{TYPE_NAMES[rec['resource_type']]}, {rec['year']}",
            "authors_display": ", ".join(rec["authors"]),
            "summary_html": html.escape(rec["summary"]),
            "summary_plain": rec["summary"], "urls": urls,
            "files": [
                {**f, "url": prefix + f["path"], "download_url": raw_prefix + f["path"]}
                for f in rec["files"]
            ],
        }
        directory = root / item["slug"]
        directory.mkdir(exist_ok=True)
        (directory / "index.html").write_text(render_dataset(item, site_url), "utf-8")
        items.append(item)
    return items


def render_dataset(item, site_url):
    esc = html.escape
    t = esc(item["title"])
    ld = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": item["title"],
        "description": item["description"],
        "creator": [{"@type": "Person", "name": name} for name in item["authors"]],
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "url": item["urls"]["html"],
        "datePublished": item["date"],
        "version": item["source_commit"],
        "distribution": [
            {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": item["urls"]["download"]}
        ],
        "keywords": item["keywords"],
        "isBasedOn": [s["url"] for s in item["sources"]],
        "citation": [f"https://doi.org/{rel['doi']}" for rel in item["related"] if rel.get("doi")],
    }
    file_links = "\n".join(
        f'<li><a href="{esc(f["url"])}">{esc(f["label"])}</a><span>{esc(f["format"])}</span></li>'
        for f in item["files"]
    )
    source_links = "\n".join(
        f'<li><a href="{esc(source["url"])}">{esc(source["label"])}</a>'
        + "".join(f' · <a href="{esc(link["url"])}">{esc(link["label"])}</a>' for link in source.get("additional_links", []))
        + f' <span class="source-count">({source["matrices"]} matrices)</span></li>'
        for source in item["sources"]
    )
    related = "\n".join(
        f'<li>{f"""<a href="{esc("../" + r['url'][len(site_url):] if r['url'].startswith(site_url) else r['url'])}">{esc(r['label'])}</a>""" if r["url"] else "Generative meta-analysis of experimental contrasts (manuscript)"} <span class="record-stage">{esc("Preprint" if r["stage"] == "preprint" else "In preparation")}</span></li>'
        for r in item["related"]
    )
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{t} | Brain, Body &amp; Cognition Outputs</title>
  <meta name="description" content="{esc(item['summary'])}">
  <link rel="icon" type="image/png" href="../assets/bbc-logo.png">
  <link rel="stylesheet" href="../assets/fonts.css">
  <link rel="stylesheet" href="../assets/theme.css">
  <link rel="stylesheet" href="../assets/output-record.css">
  <script>if(localStorage.getItem('bbc-papers-theme')==='dark')document.documentElement.setAttribute('data-theme','dark');</script>
  <script src="../assets/theme.js" defer></script>
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False, indent=2)}</script>
</head>
<body>
  <header class="wp-topbar">
    <div class="wp-topbar-inner">
      <div class="wp-brand-wrap"><a class="wp-brand" href="https://brain-body-cognition.github.io/"><img src="../assets/bbc-logo.png" alt="Brain, Body &amp; Cognition" width="30" height="30"><span class="wp-brand-name">Brain, Body &amp; Cognition</span></a><span class="wp-brand-sep">/</span><a class="wp-brand-series" href="../">outputs</a></div>
      <nav class="wp-topbar-links" aria-label="Site links"><a class="active" href="../">outputs</a><a href="https://brain-body-cognition.github.io/phrenic/">phrenic Lab</a><a href="https://brain-body-cognition.github.io/neuroresp/">neuroresp</a><a href="https://brain-body-cognition.github.io/genma-lab/">GenMA Lab</a><a href="https://github.com/brain-body-cognition">GitHub</a></nav>
    </div>
  </header>
  <div class="page-grid">
    <main>
      <div class="eyebrow"><span>Dataset · {item['year']}</span></div>
      <h1>{t}</h1>
      <p class="authors">{esc(item['authors_display'])}</p>
      <p class="venue">University of Hull</p>
      <section aria-label="Abstract"><h2>Abstract</h2><p>{esc(item['description'])}</p></section>
      <h2>Sources</h2>
      <p>OpenCogData contributes 291 matrices from 91 publications; six additional open releases supply 53 matrices from six publications.</p>
      <ul class="record-links">{source_links}</ul>
      <p>The supplement contains the study bibliography and details of comparison selection and extraction.</p>
      <h2>Related research</h2>
      <ul class="record-links">{related}</ul>
      <p class="back-row"><a href="../">&larr; Back to all outputs</a></p>
    </main>
    <aside class="rail" aria-label="Files and metadata">
      <section class="record-section"><h2>Data and documentation</h2><a class="btn-primary" href="{esc(item['urls']['download'])}">Download matrices.csv</a><ul class="link-list">{file_links}</ul></section>
      <section class="record-section"><h2>Citation</h2><p class="record-citation">Lindsay, S. ({item["year"]}). <em>{t}</em> [Data set]. <a href="{esc(item["urls"]["source"])}">GitHub.</a></p></section>
      <section class="record-section"><h2>Licence</h2><p><a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a></p><h2>Keywords</h2><p>{esc(', '.join(item['keywords']))}</p></section>
    </aside>
  </div>
</body>
</html>
"""


def render_software(item):
    esc = html.escape
    title = esc(item["title"])
    u = item["urls"]
    ld = {
        "@context": "https://schema.org", "@type": "SoftwareSourceCode",
        "name": item["title"], "description": item["description"],
        "creator": [{"@type": "Person", "name": name} for name in item["authors"]],
        "license": "https://opensource.org/licenses/MIT", "url": u["html"],
        "datePublished": item["date"], "version": item["version"],
        "identifier": u["doi"], "codeRepository": u["source"],
        "programmingLanguage": "Python", "sameAs": [u["doi"], u["release"]],
        "keywords": item["keywords"],
    }
    file_links = "\n".join(
        f'<li><a href="{esc(f["url"])}">{esc(f["label"])}</a><span>{esc(f["format"])}</span></li>'
        for f in item["files"]
    )
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} | Brain, Body &amp; Cognition Outputs</title>
  <meta name="description" content="{esc(item['summary'])}">
  <link rel="icon" type="image/png" href="../assets/bbc-logo.png">
  <link rel="stylesheet" href="../assets/fonts.css">
  <link rel="stylesheet" href="../assets/theme.css">
  <link rel="stylesheet" href="../assets/output-record.css">
  <script>if(localStorage.getItem('bbc-papers-theme')==='dark')document.documentElement.setAttribute('data-theme','dark');</script>
  <script src="../assets/theme.js" defer></script>
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False, indent=2)}</script>
</head>
<body>
  <header class="wp-topbar">
    <div class="wp-topbar-inner">
      <div class="wp-brand-wrap"><a class="wp-brand" href="https://brain-body-cognition.github.io/"><img src="../assets/bbc-logo.png" alt="Brain, Body &amp; Cognition" width="30" height="30"><span class="wp-brand-name">Brain, Body &amp; Cognition</span></a><span class="wp-brand-sep">/</span><a class="wp-brand-series" href="../">outputs</a></div>
      <nav class="wp-topbar-links" aria-label="Site links"><a class="active" href="../">outputs</a><a href="https://brain-body-cognition.github.io/phrenic/">phrenic Lab</a><a href="https://brain-body-cognition.github.io/neuroresp/">neuroresp</a><a href="https://brain-body-cognition.github.io/genma-lab/">GenMA Lab</a><a href="https://github.com/brain-body-cognition">GitHub</a></nav>
    </div>
  </header>
  <div class="page-grid">
    <main>
      <div class="eyebrow software-eyebrow"><img class="software-icon-light" src="https://brain-body-cognition.github.io/assets/logos/genma-icon-light.svg" alt=""><img class="software-icon-dark" src="https://brain-body-cognition.github.io/assets/logos/genma-icon-dark.svg" alt=""><span>Software · v{esc(item['version'])} · 2026</span></div>
      <h1>{title}</h1>
      <p class="authors">{esc(item['authors_display'])}</p>
      <p class="venue">University of Hull</p>
      <section aria-label="Abstract"><h2>Abstract</h2><p>{esc(item['description'])}</p></section>
      <h2>Explore GenMA</h2>
      <p><a href="{esc(u['lab'])}">GenMA Lab</a> is an interactive browser simulator for experimental design, meta-analysis and publication bias.</p>
      <ul class="record-links">
        <li><a href="{esc(u['source'])}">GitHub repository</a></li>
        <li><a href="{esc(u['docs'])}">Documentation and worked examples</a></li>
        <li><a href="{esc(u['release'])}">Version {esc(item['version'])} release</a></li>
        <li><a href="{esc(u['zenodo'])}">Zenodo archive</a></li>
      </ul>
      <p class="back-row"><a href="../">&larr; Back to all outputs</a></p>
    </main>
    <aside class="rail" aria-label="Files and metadata">
      <section class="record-section"><h2>Software and documentation</h2><a class="btn-primary" href="{esc(u['download'])}">Download source archive</a><ul class="link-list">{file_links}</ul></section>
      <section class="record-section"><h2>Citation</h2><p class="record-citation">Lindsay, S. (2026). <em>{title}</em> (Version {esc(item['version'])}) [Computer software]. Zenodo. <a href="{esc(u['doi'])}">{esc(item['doi'])}</a></p><p>All versions: <a href="{esc(u['concept_doi'])}">{esc(item['concept_doi'])}</a></p></section>
      <section class="record-section"><h2>Licence</h2><p><a href="https://opensource.org/licenses/MIT">MIT</a> (software). Adapted research data and analytical outputs: <a href="{esc(u['source'])}/blob/v0.1.1/DATA-ATTRIBUTION.md">source attribution and licences</a>.</p><h2>Keywords</h2><p>{esc(', '.join(item['keywords']))}</p></section>
    </aside>
  </div>
</body>
</html>
"""
