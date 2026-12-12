#!/usr/bin/env python3
"""Generate abstract-and-PDF archive pages and rebuild the Outputs index, catalog.json, and llms.txt."""

import html
import json
import re
import subprocess
import sys
from pathlib import Path

from output_records import RESOURCE_TYPES, TYPE_NAMES, build_output_items

ROOT = Path(__file__).resolve().parent.parent
RAW_JSON = Path("/tmp/paper_port_prototype/backlist_raw.json")
DATA_JSON = ROOT / "data" / "backlist_papers.json"
SITE_URL = "https://brain-body-cognition.github.io/outputs/"

# Verified verbatim abstracts extracted from the 9 PDFs / OSF / stage2_manuscript.qmd
EXTRACTED_ABSTRACTS = {
    "lindsay-2018-novel-word-visual-perception": (
        "Previous studies investigating effects of language comprehension on spatial processing have used existing words with "
        "pre-existing spatial associations. Here participants learnt novel words and novel objects with spatial associations. "
        "Following training, participants had to judge whether a visual object matched a word. Objects could match in identity "
        "or in spatial location. In Experiment 1, participants learnt just novel words and objects; Experiment 2 compared "
        "performance with existing objects with pre-existing spatial associations. We found mismatching (but task irrelevant) "
        "spatial information interfered with judgements of object identity, but only for novel words. In Experiment 3, we "
        "altered correspondence between visual targets and semantics using a target discrimination task, where the target had "
        "no relationship to the verbal cue. We found the opposite results to the previous two studies, as responses to spatially "
        "matching targets were slower than spatially mismatching targets. We discuss implications for embodied and non-embodied "
        "accounts of these findings."
    ),
    "lindsay-2012-novel-words-past-tenses": (
        "Two experiments addressed how novel verbs come to be represented in the auditory input lexicon, and how the inflected "
        "forms of such novel words are acquired and recognised. Participants were introduced to new spoken forms as uninflected "
        "verbs. These varied in whether they contained a final /d/ (e.g., confald or confal). Either immediately after training "
        "or a week later they performed phonetic categorisation on variants of these forms that ended with an ambiguous phoneme "
        "on a /d/-/t/ continuum. Lexical influences in categorisation would be demonstrated by a /d/ response bias, consistent "
        "with either the learnt uninflected form (e.g., confald) or a regular past tense inflection of the learnt form (e.g., "
        "confalled). In Experiment 1, lexical effects on categorisation were present for both word types, immediately and a week "
        "after exposure. Experiment 2 replicated and extended these findings using degraded stimuli. While lexical effects on "
        "response choice were present straight away, lexical facilitation of response speed was stronger after a week. These "
        "findings provide evidence for an account of verb learning in which rapidly stored word form information can have "
        "immediate lexical properties in some respects, such as allowing generalisation of existing knowledge of verb morphology "
        "to new words. However, consolidation over time enhances these representations, enabling swift lexical influences on "
        "phoneme perception. Implications for theories of the representation of inflectional forms and the time course of "
        "lexical processing of novel words are discussed."
    ),
    "lindsay-2012-word-learning-lifespan": (
        "The scientific study of word learning across the lifespan is concerned with how adult language users come to acquire "
        "words in their own language, and how these lexical representations develop over time. This can be distinguished from "
        "the study of vocabulary acquisition in children and in second language learning, though these fields share common goals "
        "in seeking to understand the processes involved in the acquisition of novel word forms, meanings, and the linking of "
        "forms to meaning."
    ),
    "lindsay-2009-spaced-learning-novel-words": (
        "Learning a new word involves integration with existing lexical knowledge. Previous work has shown that sleep-dependent "
        "memory consolidation processes are important for the engagement of novel items in lexical competition. We used spaced "
        "learning and testing to investigate memory for novel words and their lexicalization across the course of a single day, "
        "compared with a day later. We expected that the benefits of spaced learning would enhance knowledge of the novel words, "
        "and may provide the interleaving of new and old information that allows lexicalization to occur. The degree to which a "
        "new word engaged in lexical competition with phonological neighbors was employed as a marker for lexicalization. We "
        "found evidence for enhancements in memory performance following a time period including sleep, but we also found "
        "lexical competition effects emerging within a single day. This suggests that while sleep-dependent memory consolidation "
        "may be sufficient for lexicalization, it is not a necessary pre-condition."
    ),
    "lucas-2026-novel-words-mouse-tracking": (
        "This study investigated lexical competition effects in novel word learning using mouse tracking methodology. We "
        "conducted two experiments examining how and when novel word representations become lexicalised, focusing on their "
        "ability to engage in competition with existing lexical entries. In Experiment 1, we used mouse tracking to conceptually "
        "replicate Weighall et al.'s (2017) eye tracking study, examining lexical competition between newly learnt word-referent "
        "pairs and familiar words both immediately after learning and following overnight consolidation. Mixed-effects analyses "
        "demonstrated immediate lexical competition effects for novel words. Competition did not differ significantly between "
        "words learnt on the previous day and those learnt on the day of testing. Experiment 2 demonstrated that displaying the "
        "referent associated with a newly learnt phonological competitor increased immediate lexical competition, even when "
        "targets in both conditions had trained phonological neighbours. The temporal dynamics of mouse trajectories revealed "
        "that familiar words produced earlier and larger peak competition effects compared to newly learnt words. These findings "
        "support models of word learning that allow for rapid lexical integration, while acknowledging that newly formed lexical "
        "representations may not immediately exhibit the same processing characteristics as well-established words."
    ),
    "roberts-2026-respiratory-phase-attention": (
        "Recent studies suggest that respiration may influence visuospatial processing. In two experiments, Belli and Fischer "
        "(2024) reported faster detection of targets on the right at inhalation peaks and targets on the left at exhalation "
        "troughs. We sought to replicate those findings and to test whether the influence of breathing phase on spatial "
        "responding would also extend to the vertical dimension. Experiment 1 used a visual probe detection task and Experiment "
        "2 used an exogenous Posner cueing task. Targets appeared at horizontal and vertical locations, with trials manually "
        "triggered at visually identified inhalation peaks and exhalation troughs. Across both experiments, the predicted spatial "
        "pattern did not emerge on either axis. Experiment 1 yielded no reliable phase effect, whereas Experiment 2 showed "
        "shorter reaction times in the inhalation condition than in the exhalation condition across target locations, consistent "
        "with a general change in response speed associated with inhalation."
    ),
    "terry-2026-fault-in-our-stars": (
        "Statistics anxiety is widely recognised as a barrier to student learning, and the Statistics Anxiety Rating Scale "
        "(STARS) is its most widely used self-report measure. However, it remains unclear whether the STARS captures a construct "
        "distinct from mathematics anxiety or reflects a jangle fallacy. Using a large international sample of undergraduate "
        "students (N = 6,885) from 83 universities across 33 countries, we examined the empirical distinctiveness of the STARS "
        "relative to the Revised Mathematics Anxiety Rating Scale (R-MARS). Across four criteria, the evidence indicated "
        "substantial overlap. First, correlations between the STARS and R-MARS were consistently strong. Second, exploratory "
        "and confirmatory factor analyses showed that items clustered primarily by type of educational experience (e.g., tests, "
        "help-seeking, interpretation) rather than by domain, with limited and unstable domain-specific factors. Third, both "
        "scales demonstrated statistically equivalent associations with 11 theoretically related anxiety and education variables. "
        "Fourth, the R-MARS explained negligible incremental variance beyond the STARS across these outcomes. Together, the "
        "findings suggest that the STARS and R-MARS largely measure the same underlying construct. Their continued separate use "
        "risks redundancy, conceptual fragmentation, and statistical artefacts, underscoring the need for clearer construct "
        "definition and more precise measurement tools."
    ),
    "lindsay-2026-sleep-associative-inference": (
        "Sleep can help preserve learned associations, but evidence that it also helps people draw new inferences from them is "
        "mixed. We tested both outcomes in the same task, comparing performance after a 12-hour overnight interval with "
        "performance after a daytime interval of the same length. In an online experiment, participants learned overlapping "
        "object pairs (A-B and B-C) and were tested on them immediately and again after the delay. Only at the delayed test were "
        "they asked to infer the relationship between objects linked through the shared item (A-C). We analysed accuracy and "
        "response times using Bayesian multilevel models. Memory for the learned pairs declined in both groups, and inference "
        "accuracy remained close to chance. Inferences were more likely to be correct when participants also recognised both of "
        "the pairs needed to make them. Overall, the results gave no clear evidence of an overnight benefit for memory or "
        "inference and were consistent with participants retrieving and combining the learned pairs at test."
    ),
    "richards-2026-oral-nasal-visual-search": (
        "Neural activity can be entrained by nasal respiration, which has motivated claims that breathing route can influence "
        "attention. Yoshimura et al. (2019) reported slower performance during enforced oral compared with nasal breathing in a "
        "difficult orientation-based visual search task, with a pattern consistent with an intercept shift rather than reduced "
        "search efficiency. We conducted a pre-registered replication and extension of their Experiment 2 using a "
        "within-participant design (N = 71 analysed after pre-registered exclusions). Participants completed an orientation "
        "visual search task under enforced oral and nasal breathing across a wider range of target-distractor similarity (2° to "
        "6°). We analysed reaction times alongside set-size slopes and intercepts, and examined accuracy to assess speed-accuracy "
        "trade-offs. The task produced robust and theoretically expected effects of target presence, set size, and similarity, "
        "confirming sensitivity to difficulty. In contrast, breathing route did not influence overall reaction time, search "
        "slopes, intercepts, or error rates. Bayesian model comparisons favoured models that excluded breathing-route effects. "
        "Under these conditions, enforced oral versus nasal breathing does not appear to measurably modulate visual search "
        "performance in healthy adults."
    ),
}

PREPRINT_DOIS = {
    "terry-2026-fault-in-our-stars": "10.31234/osf.io/gzucd_v2",
    "wibroe-2026-sleep-associative-inference": "10.31234/osf.io/836jh_v1",
}

ZENODO_URLS = {
    "wibroe-2026-sleep-associative-inference": "https://doi.org/10.5281/zenodo.25009472",
}

ENTRY_OVERRIDES = {
    "lindsay-2026-sleep-associative-inference": {
        "slug": "wibroe-2026-sleep-associative-inference",
        "authors_apa": "Wibroe, J., & Lindsay, S.",
        "cite_md": "Wibroe, J., & Lindsay, S. (Under review). No evidence that overnight sleep improves associative inference. *Manuscript under review*.",
    },
}


SERVICE_ICONS = {
    "pdf": (
        '<svg class="link-ico" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.45" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path d="M4 1.75h5.2L12.75 5.3v8.95H4z"/><path d="M9.2 1.75V5.3h3.55"/>'
        '<path d="M6.2 8.9h3.6M6.2 11.4h2.5"/></svg>'
    ),
    "doi": (
        '<svg class="link-ico" viewBox="0 0 16 16" fill="none" aria-hidden="true">'
        '<circle cx="8" cy="8" r="6.7" stroke="currentColor" stroke-width="1.35"/>'
        '<path d="M7.65 4.4v6.35M7.65 7.75a1.85 1.85 0 1 0 0 2.9" stroke="currentColor" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round"/>'
        '<circle cx="10.6" cy="5.35" r="0.8" fill="currentColor"/>'
        '<path d="M10.6 7.2v3.55" stroke="currentColor" stroke-width="1.35" stroke-linecap="round"/></svg>'
    ),
    "psyarxiv": (
        '<svg class="link-ico" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.45" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path d="M8 2.2v11.6M6.1 13.8h3.8"/>'
        '<path d="M3.2 4.1c0 3.7 1.85 5.5 4.8 5.5s4.8-1.8 4.8-5.5"/></svg>'
    ),
    "biorxiv": (
        '<svg class="link-ico" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path d="M4.5 2.2c0 3.6 7 3.6 7 5.8s-7 2.2-7 5.8"/>'
        '<path d="M11.5 2.2c0 3.6-7 3.6-7 5.8s7 2.2 7 5.8"/>'
        '<path d="M5.4 5h5.2M5.4 11h5.2"/></svg>'
    ),
    "osf": (
        '<svg class="link-ico" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">'
        '<circle cx="8" cy="2.5" r="1.45"/><circle cx="11.9" cy="4.1" r="1.45"/>'
        '<circle cx="13.5" cy="8" r="1.45"/><circle cx="11.9" cy="11.9" r="1.45"/>'
        '<circle cx="8" cy="13.5" r="1.45"/><circle cx="4.1" cy="11.9" r="1.45"/>'
        '<circle cx="2.5" cy="8" r="1.45"/><circle cx="4.1" cy="4.1" r="1.45"/></svg>'
    ),
    "zenodo": (
        '<svg class="link-ico" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.45" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<rect x="1.75" y="1.75" width="12.5" height="12.5" rx="2.4"/>'
        '<path d="M5.1 5.2h5.8L5.1 10.8h5.8"/></svg>'
    ),
    "github": (
        '<svg class="link-ico" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">'
        '<path fill-rule="evenodd" d="M8 1.4a6.6 6.6 0 0 0-2.09 12.86c.33.06.45-.14.45-.32v-1.14'
        'c-1.84.4-2.23-.89-2.23-.89-.3-.77-.74-.97-.74-.97-.6-.41.05-.4.05-.4.67.05 1.02.68 1.02.68'
        '.59 1.02 1.56.72 1.94.55.06-.43.23-.72.42-.89-1.47-.17-3.01-.73-3.01-3.27 0-.72.26-1.31.68-1.77'
        '-.07-.17-.3-.84.06-1.75 0 0 .56-.18 1.82.68a6.35 6.35 0 0 1 3.32 0c1.26-.86 1.82-.68 1.82-.68'
        '.36.91.13 1.58.06 1.75.43.46.68 1.05.68 1.77 0 2.55-1.55 3.1-3.02 3.26.24.21.45.61.45 1.24'
        'v1.83c0 .18.12.38.45.32A6.6 6.6 0 0 0 8 1.4z"/></svg>'
    ),
    "phrenic": (
        '<svg class="link-ico" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path d="M1.5 7.5c1.5 0 2.4-3.6 3.7-3.6s2.2 3.6 3.6 3.6 2.3-3.6 3.6-3.6 1.7 3.6 2.1 3.6"/>'
        '<path d="M1.5 12.6h4.2V10h3.1v2.6h3.4V10h2.3"/></svg>'
    ),
    "web": (
        '<svg class="link-ico" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.35" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<circle cx="8" cy="8" r="6.25"/><path d="M1.9 8h12.2M8 1.75c1.7 1.8 2.6 4 2.6 6.25s-.9 4.45-2.6 6.25'
        'M8 1.75c-1.7 1.8-2.6 4-2.6 6.25s.9 4.45 2.6 6.25"/></svg>'
    ),
    "bib": (
        '<svg class="link-ico" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path d="M5.6 2.8c-1.1 0-1.6.6-1.6 1.7v1.8c0 .9-.4 1.5-1.2 1.7.8.2 1.2.8 1.2 1.7v1.8c0 1.1.5 1.7 1.6 1.7"/>'
        '<path d="M10.4 2.8c1.1 0 1.6.6 1.6 1.7v1.8c0 .9.4 1.5 1.2 1.7-.8.2-1.2.8-1.2 1.7v1.8c0 1.1-.5 1.7-1.6 1.7"/></svg>'
    ),
}

def icon_svg(name: str) -> str:
    return SERVICE_ICONS.get(name, "")

def icon_for_extra(label: str, href: str) -> str:
    low_l = label.lower()
    low_h = href.lower()
    if "phrenic" in low_l or "/phrenic/" in low_h:
        return "phrenic"
    if "github.com" in low_h or "code" in low_l:
        return "github"
    if "zenodo" in low_h or "zenodo" in low_l:
        return "zenodo"
    if "psyarxiv" in low_h or "psyarxiv" in low_l:
        return "psyarxiv"
    if "biorxiv" in low_h or "biorxiv" in low_l:
        return "biorxiv"
    if "osf.io" in low_h or "osf" in low_l:
        return "osf"
    if "doi.org" in low_h or "target article" in low_l:
        return "doi"
    return "web"

def preprint_venue_label(e: dict) -> str:
    if e.get("psyarxiv") or (e.get("doi") and ("osf.io" in e["doi"] or e["doi"].startswith("10.31234/"))):
        return f"PsyArXiv, {e['year']}"
    if e.get("osf"):
        return f"OSF, {e['year']}"
    return f"Under review, {e['year']}"

def md_italics_to_html(text: str) -> str:
    esc = html.escape(text)
    return re.sub(r"\*([^*]+)\*", r"<em>\1</em>", esc)

def strip_md(text: str) -> str:
    return text.replace("*", "")

def format_authors_display(e: dict) -> str:
    cr = e.get("cr_authors") or []
    if cr:
        if len(cr) > 6:
            return ", ".join(cr[:5]) + ", et al."
        return ", ".join(cr)
    return e["authors_apa"]

def short_summary(abstract: str, max_chars: int = 245) -> str:
    sents = re.split(r"(?<=[.!?])\s+", abstract.strip())
    out = sents[0] if sents else abstract.strip()
    if len(out) < 115 and len(sents) > 1:
        cand = out + " " + sents[1]
        if len(cand) <= max_chars + 45:
            out = cand
    if len(out) > max_chars + 45:
        out = out[:max_chars].rsplit(" ", 1)[0].rstrip(",;:") + "..."
    return out

def make_bib_key(slug: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", slug).strip("_")

def make_bibtex(e: dict) -> str:
    key = make_bib_key(e["slug"])
    authors = e.get("cr_authors") or [a.strip() for a in re.split(r",\s*&\s*|\s*&\s*", e["authors_apa"]) if a.strip()]
    author_bib = " and ".join(authors) if e.get("cr_authors") else e["authors_apa"]
    venue_plain = e.get("journal") or strip_md(e["venue_md"]).split(",")[0].strip()
    if e["status"] == "preprint":
        lines = [
            f"@misc{{{key},",
            f"  author = {{{author_bib}}},",
            f"  title = {{{e['title']}}},",
            f"  year = {{{e['year']}}},",
            ("  howpublished = {PsyArXiv preprint}," if e.get("accepted_journal")
             else "  howpublished = {Preprint / manuscript under review},"),
        ]
        if e.get("doi"):
            lines.append(f"  doi = {{{e['doi']}}},")
        elif e.get("psyarxiv") or e.get("osf"):
            lines.append(f"  url = {{{e.get('psyarxiv') or e.get('osf')}}},")
        lines.append("}")
        return "\n".join(lines) + "\n"
    is_inproc = "Proceedings" in venue_plain or "In " in e["venue_md"]
    entry_type = "inproceedings" if "Proceedings" in venue_plain else ("incollection" if e["venue_md"].startswith("In ") else "article")
    lines = [
        f"@{entry_type}{{{key},",
        f"  author = {{{author_bib}}},",
        f"  title = {{{e['title']}}},",
        f"  year = {{{e['year']}}},",
    ]
    if entry_type == "article":
        lines.append(f"  journal = {{{venue_plain}}},")
    else:
        lines.append(f"  booktitle = {{{venue_plain}}},")
    if e.get("volume"):
        lines.append(f"  volume = {{{e['volume']}}},")
    if e.get("issue"):
        lines.append(f"  number = {{{e['issue']}}},")
    if e.get("pages"):
        lines.append(f"  pages = {{{e['pages']}}},")
    if e.get("doi"):
        lines.append(f"  doi = {{{e['doi']}}},")
    elif e.get("paper_url"):
        lines.append(f"  url = {{{e['paper_url']}}},")
    lines.append("}")
    return "\n".join(lines) + "\n"

def make_apa_plain(e: dict) -> str:
    base = strip_md(e["cite_md"]).rstrip(".")
    if e.get("doi"):
        return f"{base}. https://doi.org/{e['doi']}"
    if e.get("psyarxiv"):
        return f"{base}. {e['psyarxiv']}"
    if e.get("osf"):
        return f"{base}. {e['osf']}"
    if e.get("paper_url"):
        return f"{base}. {e['paper_url']}"
    return base + "."

def make_ris(e: dict) -> str:
    ty = "JOUR" if e["status"] == "published" else "UNPB"
    lines = [f"TY  - {ty}"]
    authors = e.get("cr_authors") or [e["authors_apa"]]
    for a in authors[:25]:
        lines.append(f"AU  - {a}")
    lines.append(f"TI  - {e['title']}")
    venue = e.get("journal") or strip_md(e["venue_md"]).split(",")[0].strip()
    if e.get("accepted_journal") and e["status"] == "preprint":
        lines.append("PB  - PsyArXiv")
        if e.get("psyarxiv"):
            lines.append(f"UR  - {e['psyarxiv']}")
    elif venue:
        lines.append(f"JO  - {venue}")
    lines.append(f"PY  - {e['year']}")
    if e.get("volume"):
        lines.append(f"VL  - {e['volume']}")
    if e.get("issue"):
        lines.append(f"IS  - {e['issue']}")
    if e.get("pages"):
        lines.append(f"SP  - {e['pages']}")
    if e.get("doi"):
        lines.append(f"DO  - {e['doi']}")
    lines.append("ER  - ")
    return "\n".join(lines) + "\n"

def render_paper_page(e: dict) -> str:
    has_pdf = (ROOT / e["slug"] / "paper.pdf").exists()
    is_pub = e["status"] == "published"
    accepted = not is_pub and bool(e.get("accepted_journal"))
    badge_text = "Published" if is_pub else ("Accepted" if accepted else "Preprint")
    badge_cls = "eyebrow-status status-published" if is_pub else ("eyebrow-status status-accepted" if accepted else "eyebrow-status status-preprint")
    venue_label = e.get("journal") or strip_md(e["venue_md"]).split(",")[0].strip()
    if not venue_label or venue_label.lower().startswith("manuscript"):
        venue_label = "Preprint"
    eyebrow_venue = f"{venue_label}, {e['year']}" if is_pub else preprint_venue_label(e)
    eyebrow_venue_html = f'\n        <span>{html.escape(eyebrow_venue)}</span>' if not accepted else ""
    authors_disp = format_authors_display(e)
    apa_plain = make_apa_plain(e)
    apa_html = md_italics_to_html(e["cite_md"]).rstrip(".") + (
        f'. https://doi.org/{html.escape(e["doi"])}' if e.get("doi") else (
            f'. {html.escape(e["psyarxiv"])}' if e.get("psyarxiv") else (
                f'. {html.escape(e["osf"])}' if e.get("osf") else (
                    f'. {html.escape(e["paper_url"])}' if e.get("paper_url") else "."
                )
            )
        )
    )
    bibtex = make_bibtex(e)
    ris = make_ris(e)

    # Scholar meta tags
    meta_lines = [
        f'  <meta name="citation_title" content="{html.escape(e["title"])}">',
    ]
    for a in (e.get("cr_authors") or [e["authors_apa"]])[:30]:
        meta_lines.append(f'  <meta name="citation_author" content="{html.escape(a)}">')
    meta_lines.append(f'  <meta name="citation_publication_date" content="{e["year"]}">')
    if is_pub and e.get("journal"):
        meta_lines.append(f'  <meta name="citation_journal_title" content="{html.escape(e["journal"])}">')
    if e.get("volume"):
        meta_lines.append(f'  <meta name="citation_volume" content="{html.escape(e["volume"])}">')
    if e.get("issue"):
        meta_lines.append(f'  <meta name="citation_issue" content="{html.escape(e["issue"])}">')
    if e.get("doi"):
        meta_lines.append(f'  <meta name="citation_doi" content="{html.escape(e["doi"])}">')
    if has_pdf:
        meta_lines.append(f'  <meta name="citation_pdf_url" content="{SITE_URL}{e["slug"]}/paper.pdf">')

    # JSON-LD
    ld = {
        "@context": "https://schema.org",
        "@type": "ScholarlyArticle",
        "headline": e["title"],
        "datePublished": str(e["year"]),
        "author": [{"@type": "Person", "name": a} for a in (e.get("cr_authors") or [e["authors_apa"]])[:25]],
        "url": f"{SITE_URL}{e['slug']}/",
    }
    if e.get("doi"):
        ld["sameAs"] = f"https://doi.org/{e['doi']}"

    # Links in right rail
    rail_links = []
    if not is_pub and e.get("psyarxiv"):
        rail_links.append(
            f'<li><a href="{html.escape(e["psyarxiv"])}">{icon_svg("psyarxiv")}<span>PsyArXiv preprint</span></a><span class="link-meta">PsyArXiv ↗</span></li>'
        )
        if e.get("doi") and "osf.io" not in e["doi"] and not e["doi"].startswith("10.31234/"):
            rail_links.append(
                f'<li><a href="https://doi.org/{html.escape(e["doi"])}">{icon_svg("doi")}<span>Preprint DOI</span></a><span class="link-meta">DOI ↗</span></li>'
            )
    elif e.get("doi"):
        lbl = "Publisher version" if is_pub else "Preprint DOI"
        rail_links.append(
            f'<li><a href="https://doi.org/{html.escape(e["doi"])}">{icon_svg("doi")}<span>{lbl}</span></a><span class="link-meta">DOI ↗</span></li>'
        )
    if e.get("biorxiv"):
        rail_links.append(
            f'<li><a href="{html.escape(e["biorxiv"])}">{icon_svg("biorxiv")}<span>bioRxiv preprint</span></a><span class="link-meta">bioRxiv ↗</span></li>'
        )
    if e.get("osf"):
        rail_links.append(
            f'<li><a href="{html.escape(e["osf"])}">{icon_svg("osf")}<span>OSF materials</span></a><span class="link-meta">OSF ↗</span></li>'
        )
    if e.get("paper_url"):
        rail_links.append(
            f'<li><a href="{html.escape(e["paper_url"])}">{icon_svg("web")}<span>Proceedings page</span></a><span class="link-meta">Web ↗</span></li>'
        )
    if e.get("code_url"):
        rail_links.append(
            f'<li><a href="{html.escape(e["code_url"])}">{icon_svg("github")}<span>Code &amp; data</span></a><span class="link-meta">GitHub ↗</span></li>'
        )
    if e.get("zenodo_url"):
        rail_links.append(
            f'<li><a href="{html.escape(e["zenodo_url"])}">{icon_svg("zenodo")}<span>Archived release</span></a><span class="link-meta">Zenodo ↗</span></li>'
        )
    if e["slug"] == "lindsay-2026-single-correlation-variance":
        rail_links.append('<li><a href="../covariance-matrices-2x2/"><span>Covariance matrix dataset</span></a><span class="link-meta">Dataset</span></li>')
    rail_links.append(f'<li><a href="paper.bib">{icon_svg("bib")}<span>BibTeX</span></a><span class="link-meta">.bib</span></li>')

    primary_btn = (
        f'<a class="btn-primary" href="paper.pdf">{icon_svg("pdf")}<span>Download PDF</span></a>'
        if has_pdf else (
            f'<a class="btn-primary" href="{html.escape(e.get("psyarxiv") or e.get("biorxiv") or e.get("osf") or "#")}">Open Preprint ↗</a>'
        )
    )


    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(e["title"])} | Brain, Body &amp; Cognition Outputs</title>
  <meta name="description" content="{html.escape(short_summary(e["abstract"], 180))}">
{chr(10).join(meta_lines)}
  <link rel="icon" type="image/png" href="../assets/bbc-logo.png">
  <link rel="alternate" type="application/x-bibtex" href="paper.bib" title="BibTeX citation">
  <link rel="stylesheet" href="../assets/fonts.css">
  <link rel="stylesheet" href="../assets/theme.css">
  <script>if(localStorage.getItem('bbc-papers-theme')==='dark')document.documentElement.setAttribute('data-theme','dark');</script>
  <script src="../assets/theme.js" defer></script>
  <script type="application/ld+json">
{json.dumps(ld, indent=2, ensure_ascii=False)}
  </script>
  <style>
    :root {{
      --wp-sans: "IBM Plex Sans", -apple-system, BlinkMacSystemFont, sans-serif;
      --wp-serif: "Newsreader", Georgia, serif;
      --wp-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      --wp-navy: #0b1e33;
      --wp-btn: #1f3a56;
      --wp-btn-hover: #162b40;
      --wp-teal: #007a70;
      --wp-ink: #1e293b;
      --wp-body: #273444;
      --wp-muted: #586577;
      --wp-border: #d8dde4;
      --wp-surface: #f2f5f8;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{ max-width: 100%; overflow-x: hidden; }}
    body {{ margin: 0; font-family: var(--wp-sans); font-size: 16px; line-height: 1.7; color: var(--wp-body); background: #ffffff; -webkit-font-smoothing: antialiased; }}
    .wp-topbar {{ width: 100%; background: var(--wp-navy); border-bottom: 2px solid #01cfba; }}
    .wp-topbar-inner {{ max-width: 1120px; margin: 0 auto; padding: 10px 24px; display: flex; align-items: center; justify-content: space-between; gap: 8px 24px; flex-wrap: wrap; }}
    .wp-brand-wrap {{ display: inline-flex; align-items: center; gap: 0.45rem; font-size: 0.94rem; }}
    .wp-brand {{ display: inline-flex; align-items: center; gap: 0.65rem; text-decoration: none; color: #ffffff; }}
    .wp-brand img {{ display: block; flex-shrink: 0; }}
    .wp-brand-name {{ font-weight: 600; color: #ffffff; letter-spacing: -0.01em; }}
    .wp-brand-sep {{ color: rgba(255, 255, 255, 0.35); }}
    .wp-brand-series {{ font-weight: 400; color: #d9e0e7; text-decoration: none; }}
    .wp-brand-series:hover {{ color: #ffffff; }}
    .wp-topbar-links {{ display: inline-flex; align-items: center; gap: 8px 20px; font-size: 0.85rem; flex-wrap: wrap; }}
    .wp-topbar-links a {{ color: rgba(255, 255, 255, 0.78); text-decoration: none; font-weight: 500; transition: color 0.15s ease; }}
    .wp-topbar-links a:hover, .wp-topbar-links a.active, .wp-topbar-links a[aria-current="page"] {{ color: #ffffff; }}
    .wp-topbar-links a.active, .wp-topbar-links a[aria-current="page"] {{ font-weight: 600; }}
    .page-grid {{ max-width: 1120px; margin: 0 auto; padding: 2.2rem 1.5rem 4rem; display: grid; grid-template-columns: minmax(0, 740px) minmax(0, 300px); gap: 3rem; align-items: start; }}
    .eyebrow {{ display: flex; flex-wrap: wrap; align-items: center; gap: 0.7rem; font-size: 0.83rem; color: var(--wp-muted); margin-bottom: 0.65rem; }}
    .eyebrow-status {{ display: inline-block; font-size: 0.68rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.09em; line-height: 1.25; padding: 0.22rem 0.52rem; border-radius: 2px; background: var(--wp-btn); color: #ffffff; }}
    .eyebrow-status.status-published {{ background: var(--wp-teal); }}
    .eyebrow-status.status-preprint {{ background: #1e40af; }}
    h1 {{ font-family: var(--wp-serif); font-size: 1.95rem; line-height: 1.22; font-weight: 600; letter-spacing: -0.015em; color: var(--wp-ink); margin: 0 0 0.75rem 0; }}
    .authors {{ font-size: 0.96rem; font-weight: 600; color: var(--wp-ink); margin: 0 0 0.25rem 0; }}
    .venue {{ font-size: 0.9rem; color: var(--wp-muted); margin: 0 0 1.6rem 0; }}
    .abstract-box {{ background: var(--wp-surface); border: 1px solid var(--wp-border); border-radius: 8px; padding: 1.35rem 1.5rem; margin-bottom: 1.6rem; }}
    .abstract-label {{ font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: var(--wp-muted); margin: 0 0 0.65rem 0; }}
    .abstract-box p {{ margin: 0; font-size: 0.96rem; line-height: 1.72; color: var(--wp-body); }}
    .back-row {{ margin-top: 1.2rem; padding-top: 1rem; border-top: 1px solid var(--wp-border); font-size: 0.86rem; }}
    .back-row a {{ color: var(--wp-teal); text-decoration: none; font-weight: 500; }}
    .back-row a:hover {{ text-decoration: underline; }}
    .rail {{ display: flex; flex-direction: column; gap: 1rem; position: sticky; top: 1.25rem; min-width: 0; }}
    .card {{ border: 1px solid var(--wp-border); border-radius: 8px; background: #ffffff; overflow: hidden; }}
    .card-head {{ font-size: 0.76rem; font-weight: 700; color: var(--wp-ink); background: var(--wp-surface); padding: 0.55rem 0.95rem; border-bottom: 1px solid var(--wp-border); }}
    .card-body {{ padding: 0.85rem 0.95rem; }}
    .btn-primary {{ display: inline-flex; align-items: center; justify-content: center; gap: 0.42rem; width: 100%; text-align: center; background: var(--wp-btn); color: #ffffff; text-decoration: none; font-size: 0.84rem; font-weight: 600; padding: 0.56rem 0.85rem; border-radius: 4px; margin-bottom: 0.65rem; }}
    .btn-primary:hover {{ background: var(--wp-btn-hover); }}
    .btn-primary .link-ico {{ width: 14px; height: 14px; flex-shrink: 0; color: rgba(255, 255, 255, 0.88); }}
    .link-list {{ list-style: none; padding: 0; margin: 0; }}
    .link-list li {{ display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; padding: 0.38rem 0; border-top: 1px solid #f1f5f9; font-size: 0.82rem; }}
    .link-list li:first-child {{ border-top: none; padding-top: 0.1rem; }}
    .link-list a {{ display: inline-flex; align-items: center; gap: 0.45rem; color: var(--wp-ink); text-decoration: none; font-weight: 500; }}
    .link-list a:hover {{ color: var(--wp-teal); }}
    .link-list .link-ico {{ width: 14px; height: 14px; flex-shrink: 0; color: var(--wp-muted); transition: color 0.15s ease; }}
    .link-list a:hover .link-ico {{ color: var(--wp-teal); }}
    .link-meta {{ font-family: var(--wp-mono); font-size: 0.72rem; color: var(--wp-muted); flex-shrink: 0; }}
    .cite-box {{ font-size: 0.77rem; line-height: 1.5; color: var(--wp-body); background: var(--wp-surface); border: 1px solid var(--wp-border); border-radius: 6px; padding: 0.65rem 0.75rem; margin-bottom: 0.6rem; overflow-wrap: anywhere; word-break: break-word; }}
    .cite-actions {{ display: flex; gap: 0.4rem; flex-wrap: wrap; }}
    .cite-actions button {{ font-family: var(--wp-sans); font-size: 0.75rem; font-weight: 550; padding: 0.32rem 0.68rem; border-radius: 5px; border: 1px solid #cbd5e1; background: #ffffff; color: var(--wp-ink); cursor: pointer; }}
    .cite-actions button:hover {{ border-color: var(--wp-btn); }}
    @media (max-width: 920px) {{
      .page-grid {{ grid-template-columns: 1fr; gap: 1.5rem; padding: 1.4rem 1rem 3rem; }}
      h1 {{ font-size: 1.52rem; }}
      .rail {{ position: static; }}
      .wp-topbar-inner {{ padding: 0.65rem 1rem; }}
    }}
  </style>
</head>
<body>
  <div class="wp-topbar" role="banner">
    <div class="wp-topbar-inner">
      <div class="wp-brand-wrap">
        <a class="wp-brand" href="https://brain-body-cognition.github.io/"><img src="../assets/bbc-logo.png" alt="Brain, Body &amp; Cognition" width="30" height="30"><span class="wp-brand-name">Brain, Body &amp; Cognition</span></a>
        <span class="wp-brand-sep">/</span>
        <a class="wp-brand-series" href="../">outputs</a>
      </div>
      <nav class="wp-topbar-links" aria-label="Site links">
        <a class="active" aria-current="page" href="../">outputs</a>
        <a href="https://brain-body-cognition.github.io/phrenic/">phrenic Lab</a>
        <a href="https://brain-body-cognition.github.io/neuroresp/">neuroresp</a>
        <a href="https://brain-body-cognition.github.io/genma-lab/">GenMA Lab</a>
        <a href="https://github.com/brain-body-cognition">GitHub</a>
      </nav>
    </div>
  </div>
  <div class="page-grid">
    <main>
      <div class="eyebrow">
        <span class="{badge_cls}">{badge_text}</span>{eyebrow_venue_html}
      </div>
      <h1>{html.escape(e["title"])}</h1>
      <p class="authors">{html.escape(authors_disp)}</p>
      <p class="venue">{md_italics_to_html(e["venue_md"])}</p>
      <section class="abstract-box" aria-label="Abstract">
        <div class="abstract-label">Abstract</div>
        <p>{html.escape(e["abstract"])}</p>
      </section>
      <p class="back-row"><a href="../">&larr; Back to all outputs</a></p>
    </main>
    <aside class="rail" aria-label="Downloads and citation">
      <div class="card">
        <div class="card-head">Paper &amp; Links</div>
        <div class="card-body">
          {primary_btn}
          <ul class="link-list">
            {chr(10).join("            " + li for li in rail_links)}
          </ul>
        </div>
      </div>
      <div class="card">
        <div class="card-head">Citation</div>
        <div class="card-body">
          <div id="cite-rendered" class="cite-box">{apa_html}</div>
          <div class="cite-actions">
            <button type="button" id="btn-copy-apa">Copy</button>
            <button type="button" id="btn-copy-bib">BibTeX</button>
            <button type="button" id="btn-dl-ris">RIS</button>
          </div>
        </div>
      </div>
    </aside>
  </div>
  <script>
  document.addEventListener("DOMContentLoaded", function () {{
    var apa = {json.dumps(apa_plain, ensure_ascii=False)};
    var bibtex = {json.dumps(bibtex, ensure_ascii=False)};
    var ris = {json.dumps(ris, ensure_ascii=False)};
    function flash(btn, txt) {{
      var orig = btn.textContent;
      btn.textContent = txt;
      setTimeout(function () {{ btn.textContent = orig; }}, 1400);
    }}
    var bApa = document.getElementById("btn-copy-apa");
    if (bApa) bApa.addEventListener("click", function () {{
      navigator.clipboard && navigator.clipboard.writeText(apa).then(function () {{ flash(bApa, "Copied"); }});
    }});
    var bBib = document.getElementById("btn-copy-bib");
    if (bBib) bBib.addEventListener("click", function () {{
      navigator.clipboard && navigator.clipboard.writeText(bibtex).then(function () {{ flash(bBib, "Copied"); }});
    }});
    var bRis = document.getElementById("btn-dl-ris");
    if (bRis) bRis.addEventListener("click", function () {{
      var a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([ris], {{ type: "application/x-research-info-systems" }}));
      a.download = "{e['slug']}.ris";
      a.click();
      flash(bRis, "Saved");
    }});
  }});
  </script>
</body>
</html>
"""

def main():
    src_json = DATA_JSON
    entries = json.loads(src_json.read_text("utf-8"))
    for e in entries:
        orig_slug = e["slug"]
        if orig_slug in ENTRY_OVERRIDES:
            e.update(ENTRY_OVERRIDES[orig_slug])
        if e["slug"] in EXTRACTED_ABSTRACTS:
            e["abstract"] = EXTRACTED_ABSTRACTS[e["slug"]]
            e["abstract_source"] = "pdf_or_preprint"
        elif orig_slug in EXTRACTED_ABSTRACTS:
            e["abstract"] = EXTRACTED_ABSTRACTS[orig_slug]
            e["abstract_source"] = "pdf_or_preprint"
        if e["slug"] in PREPRINT_DOIS and not e.get("doi"):
            e["doi"] = PREPRINT_DOIS[e["slug"]]
        if e["slug"] in ZENODO_URLS and not e.get("zenodo_url"):
            e["zenodo_url"] = ZENODO_URLS[e["slug"]]
        assert e["abstract"] and len(e["abstract"]) > 80, f"Missing abstract for {e['slug']}"

    # Save clean data registry
    DATA_JSON.write_text(json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8")

    # Generate each backlist page + BibTeX
    for e in entries:
        d = ROOT / e["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "paper.bib").write_text(make_bibtex(e), encoding="utf-8")
        (d / "index.html").write_text(render_paper_page(e), encoding="utf-8")

    # Full unified list: existing full web edition + 33 backlist entries
    wp01 = {
        "id": "phrenic-detection-qc",
        "slug": "phrenic-detection-qc",
        "number": "2026-01",
        "version": "v1",
        "status": "working-paper",
        "peer_reviewed": False,
        "edition": "full-web",
        "year": 2026,
        "date": "2026-12-09",
        "meta_line": "No. 2026-01, 9 December 2026",
        "status_label": "Working paper",
        "title": "Sensor-Aware Respiratory Landmark Detection, Timing Uncertainty, and Automated Quality Control Across Modalities",
        "authors_display": "Shane Lindsay, University of Hull",
        "authors": ["Shane Lindsay"],
        "summary_html": (
            "Evaluates breath-landmark detection, per-breath timing uncertainty, and automated quality control in "
            "<code>phrenic</code> across public capnography, spirometry, thoracic impedance, belt, and sleep datasets, "
            "showing how tape stiction and AC high-pass filtering shift respiratory timing independently of detector accuracy."
        ),
        "summary_plain": (
            "Benchmarks phrenic across capnography, spirometry-paired dual straps, ICU thoracic impedance, hold belts, and PSG, "
            "separating waveform precision (Frame A) from transducer stiction and AC high-pass phase advance (Frame B)."
        ),
        "doi": None,
        "license_code": "MIT",
        "extra_links": [
            ("phrenic Lab ↗", "https://brain-body-cognition.github.io/phrenic/"),
            ("Code ↗", "https://github.com/brain-body-cognition/phrenic"),
        ],
        "urls": {
            "html": f"{SITE_URL}phrenic-detection-qc/",
            "pdf": f"{SITE_URL}phrenic-detection-qc/paper.pdf",
            "markdown": f"{SITE_URL}phrenic-detection-qc/paper.md",
            "bibtex": f"{SITE_URL}phrenic-detection-qc/references.bib",
            "benchmark_csv": f"{SITE_URL}phrenic-detection-qc/tables/scorecard_open.csv",
            "explainer": "https://brain-body-cognition.github.io/phrenic/",
            "docs": "https://brain-body-cognition.github.io/phrenic/docs/detection-qc/",
            "code": "https://github.com/brain-body-cognition/phrenic",
        },
        "keywords": [
            "respiration", "breath detection", "signal quality index",
            "transducer phase lag", "respiratory sinus arrhythmia", "open-source software",
        ],
    }

    wp02 = {
        "id": "recent-remote-cue-generalisation",
        "slug": "recent-remote-cue-generalisation",
        "number": "2026-02",
        "version": "v1",
        "status": "working-paper",
        "peer_reviewed": False,
        "edition": "full-web",
        "year": 2026,
        "date": "2026-12-09",
        "meta_line": "No. 2026-02, 9 December 2026",
        "status_label": "Working paper",
        "title": "Distinguishing recent from remote memory through cue generalisation",
        "authors_display": "Shane Lindsay, University of Hull",
        "authors": ["Shane Lindsay"],
        "summary_html": (
            "Commentary on Wixted and Yilmaz (2026): both hippocampal recent LTS and consolidated cortical remote LTS can produce "
            "cue-overload competition at retrieval. Evidence from adult word learning and fast mapping shows why a single competition "
            "task cannot separate them, and how release from proactive interference and cue generalisation can."
        ),
        "summary_plain": (
            "Commentary on Wixted and Yilmaz (2026): explains why single-task lexical competition cannot separate hippocampal recent LTS "
            "from cortical remote LTS, and how release from proactive interference and cross-cue generalisation can."
        ),
        "doi": None,
        "extra_links": [
            ("Target article ↗", "https://doi.org/10.1017/s0140525x26107523"),
        ],
        "urls": {
            "html": f"{SITE_URL}recent-remote-cue-generalisation/",
            "pdf": f"{SITE_URL}recent-remote-cue-generalisation/paper.pdf",
            "markdown": f"{SITE_URL}recent-remote-cue-generalisation/paper.md",
            "bibtex": f"{SITE_URL}recent-remote-cue-generalisation/references.bib",
            "target_article": "https://doi.org/10.1017/s0140525x26107523",
        },
        "keywords": [
            "memory consolidation", "complementary learning systems", "word learning",
            "fast mapping", "lexical competition", "proactive interference", "cue generalisation",
        ],
    }

    all_items = []
    # Sort order: by year descending; within 2026 put Working Paper 2026-01 first, then preprints
    for e in entries:
        has_pdf = (ROOT / e["slug"] / "paper.pdf").exists()
        is_pub = e["status"] == "published"
        venue_short = e.get("journal") or strip_md(e["venue_md"]).split(",")[0].strip()
        if not venue_short or venue_short.lower().startswith("manuscript"):
            venue_short = "Preprint / under review"
        accepted_journal = e.get("accepted_journal") if not is_pub else None
        meta_line = f"{venue_short}, {e['year']}" if is_pub else (
            f"Accepted at {accepted_journal}" if accepted_journal else preprint_venue_label(e)
        )
        urls = {
            "html": f"{SITE_URL}{e['slug']}/",
            "bibtex": f"{SITE_URL}{e['slug']}/paper.bib",
        }
        if has_pdf:
            urls["pdf"] = f"{SITE_URL}{e['slug']}/paper.pdf"
        if e.get("doi"):
            urls["doi"] = f"https://doi.org/{e['doi']}"
        if e.get("psyarxiv"):
            urls["psyarxiv"] = e["psyarxiv"]
        if e.get("osf"):
            urls["osf"] = e["osf"]
        if e.get("code_url"):
            urls["code"] = e["code_url"]
        if e.get("zenodo_url"):
            urls["zenodo"] = e["zenodo_url"]
        if e.get("paper_url"):
            urls["proceedings"] = e["paper_url"]

        all_items.append({
            "id": e["slug"],
            "slug": e["slug"],
            "status": e["status"],
            "peer_reviewed": is_pub,
            "edition": "abstract-pdf",
            "year": e["year"],
            "date": str(e["year"]),
            "meta_line": meta_line,
            "status_label": "Published" if is_pub else ("Accepted" if accepted_journal else "Preprint"),
            "accepted_journal": accepted_journal,
            "title": e["title"],
            "authors_display": format_authors_display(e),
            "authors": e.get("cr_authors") or [e["authors_apa"]],
            "summary_html": html.escape(short_summary(e["abstract"])),
            "summary_plain": short_summary(e["abstract"]),
            "abstract": e["abstract"],
            "doi": e.get("doi"),
            "has_pdf": has_pdf,
            "urls": urls,
            "psyarxiv": e.get("psyarxiv"),
            "osf": e.get("osf"),
            "code_url": e.get("code_url"),
            "zenodo_url": e.get("zenodo_url"),
            "paper_url": e.get("paper_url"),
        })

    # Insert full-web working papers at top of 2026 (newest working paper first)
    # Read the actual Quarto-rendered abstract, not the catalogue summary.
    for item in (wp02, wp01):
        source = (ROOT / item["slug"] / "index.html").read_text("utf-8")
        match = re.search(r'<div class="abstract">\s*<div class="block-title">Abstract</div>\s*(.*?)\s*</div>', source, re.S)
        if match:
            item["abstract"] = html.unescape(re.sub(r"<[^>]+>", "", match.group(1))).strip()
    all_items.extend([wp02, wp01])
    for item in all_items:
        item["resource_type"] = "publication"
        item["type_label"] = TYPE_NAMES["publication"]
    all_items.extend(build_output_items(ROOT, SITE_URL))
    status_rank = {"working-paper": 0, "preprint": 1, "published": 2}
    def wp_sort_num(item):
        num = item.get("number") or ""
        parts = num.split("-")
        return -int(parts[1]) if len(parts) == 2 and parts[1].isdigit() else 0
    all_items.sort(key=lambda x: (-x["year"], status_rank.get(x["status"], 9), wp_sort_num(x)))

    # Group by year
    years = []
    by_year = {}
    for item in all_items:
        y = item["year"]
        if y not in by_year:
            years.append(y)
            by_year[y] = []
        by_year[y].append(item)

    sections_html = []
    for y in years:
        cards = []
        for it in by_year[y]:
            links = []
            if it["resource_type"] == "software":
                links.append(f'<a class="primary" href="{it["urls"]["html"]}">View software</a>')
                links.append(f'<a href="{html.escape(it["urls"]["source"])}">{icon_svg("github")}<span>GitHub ↗</span></a>')
                links.append(f'<a href="{html.escape(it["urls"]["lab"])}">{icon_svg("web")}<span>GenMA Lab ↗</span></a>')
                links.append(f'<a href="{html.escape(it["urls"]["doi"])}">{icon_svg("doi")}<span>DOI ↗</span></a>')
            elif it["edition"] == "resource-record":
                links.append(f'<a class="primary" href="{it["urls"]["html"]}">View dataset</a>')
                links.append(f'<a href="{html.escape(it["urls"]["download"])}"><span>CSV</span></a>')
                links.append(f'<a href="{html.escape(it["urls"]["source"])}">{icon_svg("github")}<span>Source ↗</span></a>')
            elif it["edition"] == "full-web":
                links.append(f'<a href="{it["urls"]["pdf"]}">{icon_svg("pdf")}<span>PDF</span></a>')
                for lbl, href in it.get("extra_links", []):
                    ico = icon_svg(icon_for_extra(lbl, href))
                    links.append(f'<a href="{html.escape(href)}">{ico}<span>{html.escape(lbl)}</span></a>')
            else:

                if it.get("has_pdf"):
                    links.append(f'<a href="{it["urls"]["pdf"]}">{icon_svg("pdf")}<span>PDF</span></a>')
                if it["status"] == "preprint" and it.get("psyarxiv"):
                    links.append(f'<a href="{html.escape(it["psyarxiv"])}">{icon_svg("psyarxiv")}<span>PsyArXiv ↗</span></a>')
                elif it["status"] == "preprint" and it.get("biorxiv"):
                    links.append(f'<a href="{html.escape(it["biorxiv"])}">{icon_svg("biorxiv")}<span>bioRxiv ↗</span></a>')
                elif it.get("doi"):
                    links.append(f'<a href="https://doi.org/{html.escape(it["doi"])}">{icon_svg("doi")}<span>DOI ↗</span></a>')
                elif it.get("psyarxiv"):
                    links.append(f'<a href="{html.escape(it["psyarxiv"])}">{icon_svg("psyarxiv")}<span>PsyArXiv ↗</span></a>')
                elif it.get("paper_url"):
                    links.append(f'<a href="{html.escape(it["paper_url"])}">{icon_svg("web")}<span>Proceedings ↗</span></a>')
                if it.get("osf"):
                    links.append(f'<a href="{html.escape(it["osf"])}">{icon_svg("osf")}<span>OSF ↗</span></a>')
                if it.get("code_url"):
                    links.append(f'<a href="{html.escape(it["code_url"])}">{icon_svg("github")}<span>GitHub ↗</span></a>')
                if it.get("zenodo_url"):
                    links.append(f'<a href="{html.escape(it["zenodo_url"])}">{icon_svg("zenodo")}<span>Zenodo ↗</span></a>')

            badge = (
                f'<span class="status-label status-{it["status"]}">{it["status_label"]}</span>'
                if it["resource_type"] == "publication"
                else f'<span class="status-label type-{it["resource_type"]}">{html.escape(it["type_label"])}</span>'
            )
            if it.get("accepted_journal"):
                badge = ""  # The venue line already states the acceptance.
            abstract = it.get("abstract") or (it.get("description") if it["resource_type"] != "publication" else None)
            disclosure = (f'<details class="paper-abstract"><summary>Abstract</summary><p>{html.escape(abstract)}</p></details>' if abstract else "")
            cards.append(f"""      <article class="paper-card" data-type="{it["resource_type"]}" data-status="{it["status"] or ""}">
        <div class="paper-meta"><span>{html.escape(it["meta_line"])}</span>{badge}</div>
        <h3 class="paper-title"><a href="{it["urls"]["html"]}">{html.escape(it["title"])}</a></h3>
        <p class="paper-authors">{html.escape(it["authors_display"])}</p>
        {disclosure}
        <div class="paper-links">
          {chr(10).join("          " + a for a in links)}
        </div>
      </article>""")

        sections_html.append(f"""    <section class="year-group" data-year="{y}">
      <h2 class="section-label">{y}</h2>
      <div class="paper-list">
{chr(10).join(cards)}
      </div>
    </section>""")

    n_all = len(all_items)
    n_pub = sum(1 for i in all_items if i["status"] == "published")
    n_pre = sum(1 for i in all_items if i["status"] == "preprint")
    n_wp = sum(1 for i in all_items if i["status"] == "working-paper")

    type_filters = []
    for kind, label in RESOURCE_TYPES.items():
        count = sum(it["resource_type"] == kind for it in all_items)
        disabled = ' disabled title="No entries yet"' if not count else ""
        type_filters.append(f'<button type="button" class="filter-btn" data-filter="{kind}" aria-pressed="false"{disabled}>{label} ({count})</button>')

    index_html = f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Outputs | Brain, Body &amp; Cognition</title>
  <meta name="description" content="Research publications, datasets, software, presentations and other outputs from Brain, Body &amp; Cognition at the University of Hull.">
  <link rel="icon" type="image/png" href="assets/bbc-logo.png">
  <link rel="alternate" type="application/json" href="catalog.json" title="Outputs catalog (JSON)">
  <link rel="alternate" type="text/plain" href="llms.txt" title="Outputs index (llms.txt)">
  <link rel="stylesheet" href="assets/fonts.css">
  <link rel="stylesheet" href="assets/theme.css">
  <script>if(localStorage.getItem('bbc-papers-theme')==='dark')document.documentElement.setAttribute('data-theme','dark');</script>
  <script src="assets/theme.js" defer></script>
  <style>
    :root {{
      --wp-sans: "IBM Plex Sans", -apple-system, BlinkMacSystemFont, sans-serif;
      --wp-serif: "Newsreader", Georgia, serif;
      --wp-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      --wp-navy: #0b1e33;
      --wp-btn: #1f3a56;
      --wp-btn-hover: #162b40;
      --wp-teal: #007a70;
      --wp-ink: #1e293b;
      --wp-body: #273444;
      --wp-muted: #586577;
      --wp-subtle: #586577;
      --wp-border: #d8dde4;
      --wp-surface: #f2f5f8;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{ max-width: 100%; overflow-x: hidden; }}
    body {{ margin: 0; font-family: var(--wp-sans); font-size: 16px; line-height: 1.65; color: var(--wp-body); background: #ffffff; -webkit-font-smoothing: antialiased; }}
    .wp-topbar {{ width: 100%; background: var(--wp-navy); border-bottom: 2px solid #01cfba; }}
    .wp-topbar-inner {{ max-width: 1040px; margin: 0 auto; padding: 10px 24px; display: flex; align-items: center; justify-content: space-between; gap: 8px 24px; flex-wrap: wrap; }}
    .wp-brand {{ display: inline-flex; align-items: center; gap: 0.65rem; text-decoration: none; color: #ffffff; }}
    .wp-brand img {{ display: block; flex-shrink: 0; }}
    .wp-brand-text {{ display: inline-flex; align-items: center; gap: 0.45rem; font-size: 0.94rem; }}
    .wp-brand-name {{ font-weight: 600; color: #ffffff; letter-spacing: -0.01em; }}
    .wp-brand-sep {{ color: rgba(255, 255, 255, 0.35); }}
    .wp-brand-series {{ font-weight: 400; color: #d9e0e7; text-decoration: none; }}
    .wp-topbar-links {{ display: inline-flex; align-items: center; gap: 8px 20px; font-size: 0.85rem; flex-wrap: wrap; }}
    .wp-topbar-links a {{ color: rgba(255, 255, 255, 0.78); text-decoration: none; font-weight: 500; transition: color 0.15s ease; }}
    .wp-topbar-links a:hover, .wp-topbar-links a.active, .wp-topbar-links a[aria-current="page"] {{ color: #ffffff; }}
    .wp-topbar-links a.active, .wp-topbar-links a[aria-current="page"] {{ font-weight: 600; }}
    .container {{ max-width: 1040px; margin: 0 auto; padding: 2.4rem 24px 3rem; }}
    .hero {{ margin-bottom: 1.8rem; padding-bottom: 1.5rem; border-bottom: 1px solid var(--wp-border); }}
    .hero h1 {{ font-family: var(--wp-serif); font-weight: 600; letter-spacing: -0.015em; color: var(--wp-ink); font-size: 1.95rem; line-height: 1.2; margin: 0 0 0.65rem 0; }}
    .hero p {{ margin: 0; max-width: 740px; color: var(--wp-muted); font-size: 0.98rem; }}
    .hero a {{ color: var(--wp-teal); text-decoration: underline; text-decoration-color: #cbd5e1; text-underline-offset: 2.5px; }}
    .filter-controls {{ margin-bottom: 1.8rem; }}
    .filter-label {{ font-size: 0.74rem; font-weight: 650; color: var(--wp-muted); margin: 0 0 0.38rem; }}
    .filter-bar {{ display: flex; flex-wrap: wrap; gap: 0.45rem; margin-bottom: 0.95rem; }}
    .filter-bar[hidden] {{ display: none; }}
    .filter-btn:disabled {{ opacity: 0.48; cursor: default; }}
    .filter-count {{ font-size: 0.8rem; color: var(--wp-muted); margin: 0; }}
    .filter-options {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.5rem 1.2rem; }}
    .abstract-toggle {{ display: inline-flex; align-items: center; gap: 0.4rem; font-size: 0.8rem; color: var(--wp-muted); font-weight: 550; cursor: pointer; }}
    .abstract-toggle input {{ margin: 0; width: 1rem; height: 1rem; accent-color: var(--wp-teal); cursor: pointer; }}
    .status-label.type-dataset {{ background: #5b4681; }}
    .filter-btn {{ font-family: var(--wp-sans); font-size: 0.8rem; font-weight: 550; padding: 0.36rem 0.82rem; border-radius: 4px; border: 1px solid #d8dde4; background: #ffffff; color: var(--wp-muted); cursor: pointer; }}
    .filter-btn.active {{ background: var(--wp-btn); border-color: var(--wp-btn); color: #ffffff; }}
    .filter-btn:not(.active):hover {{ border-color: var(--wp-btn); color: var(--wp-ink); }}
    .year-group[hidden] {{ display: none; }}
    .section-label {{ font-family: var(--wp-serif); font-weight: 600; letter-spacing: 0.02em; color: var(--wp-ink); font-size: 0.95rem; margin: 0 0 0.85rem 0; }}
    .paper-list {{ display: flex; flex-direction: column; gap: 1.05rem; margin-bottom: 2.2rem; }}
    .paper-card {{ border: 1px solid var(--wp-border); border-radius: 8px; padding: 1.25rem 1.45rem; background: #ffffff; box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03); }}
    .paper-card[hidden] {{ display: none; }}
    .paper-meta {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.5rem; font-size: 0.8rem; color: var(--wp-muted); font-weight: 500; margin-bottom: 0.4rem; }}
    .status-label {{ display: inline-block; font-size: 0.67rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.09em; line-height: 1.25; padding: 0.2rem 0.5rem; border-radius: 2px; background: var(--wp-btn); color: #ffffff; }}
    .status-label.status-published {{ background: var(--wp-teal); }}
    .status-label.status-preprint {{ background: #1e40af; }}
    .status-label.status-working-paper {{ background: #b45309; }}
    .paper-title {{ font-family: var(--wp-serif); font-weight: 600; letter-spacing: -0.015em; color: var(--wp-ink); font-size: 1.22rem; line-height: 1.3; margin: 0 0 0.3rem 0; }}
    .paper-title a {{ color: var(--wp-ink); text-decoration: none; }}
    .paper-title a:hover {{ color: var(--wp-teal); }}
    .paper-authors {{ font-size: 0.86rem; color: var(--wp-muted); margin: 0 0 0.65rem 0; }}
    .paper-abstract {{ font-size: 0.86rem; color: var(--wp-body); margin: 0 0 0.75rem 0; max-width: 78ch; }}
    .paper-abstract summary {{ width: fit-content; cursor: pointer; color: var(--wp-teal); font-weight: 550; }}
    .paper-abstract summary:hover {{ text-decoration: underline; }}
    .paper-abstract summary:focus-visible {{ outline: 2px solid var(--wp-teal); outline-offset: 3px; }}
    .paper-abstract p {{ margin: 0.5rem 0 0; line-height: 1.65; }}
    .paper-links {{ display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; }}
    .paper-links a {{ display: inline-flex; align-items: center; gap: 0.38rem; font-size: 0.8rem; font-weight: 550; padding: 0.34rem 0.72rem; border-radius: 4px; text-decoration: none; border: 1px solid #d8dde4; color: var(--wp-ink); background: #ffffff; transition: border-color 0.15s ease, color 0.15s ease; }}
    .paper-links a .link-ico {{ width: 14px; height: 14px; flex-shrink: 0; color: var(--wp-muted); transition: color 0.15s ease; }}
    .paper-links a.primary {{ background: var(--wp-btn); border-color: var(--wp-btn); color: #ffffff; }}
    .paper-links a.primary:hover {{ background: var(--wp-btn-hover); }}
    .paper-links a:not(.primary):hover {{ border-color: var(--wp-btn); }}
    .paper-links a:not(.primary):hover .link-ico {{ color: var(--wp-teal); }}
    .site-footer {{ border-top: 1px solid var(--wp-border); padding: 32px 0 42px; color: var(--wp-muted); font-size: 0.92rem; }}
    .site-footer-inner {{ max-width: 1040px; margin: 0 auto; padding-inline: 24px; }}
    .site-footer p {{ margin: 0 0 12px; max-width: 74ch; }}
    .site-footer a {{ color: var(--wp-teal); text-decoration: none; text-underline-offset: 0.17em; }}
    .site-footer a:hover {{ text-decoration: underline; }}
    .site-footer-links {{ display: flex; flex-wrap: wrap; gap: 4px 18px; font-size: 0.89rem; }}
    @media (max-width: 720px) {{
      .wp-topbar-inner {{ padding: 10px 18px; }}
      .container {{ padding: 1.6rem 18px 2.5rem; }}
      .site-footer-inner {{ padding-inline: 18px; }}
      .hero h1 {{ font-size: 1.55rem; }}
      .paper-card {{ padding: 1.05rem 1.1rem; }}
    }}
  </style>
</head>
<body>
  <div class="wp-topbar" role="banner">
    <div class="wp-topbar-inner">
      <div class="wp-brand-text">
        <a class="wp-brand" href="https://brain-body-cognition.github.io/"><img src="assets/bbc-logo.png" alt="Brain, Body &amp; Cognition" width="30" height="30"><span class="wp-brand-name">Brain, Body &amp; Cognition</span></a>
        <span class="wp-brand-sep">/</span>
        <a class="wp-brand-series" href="./">outputs</a>
      </div>
      <nav class="wp-topbar-links" aria-label="Site links">
        <a class="active" aria-current="page" href="./">outputs</a>
        <a href="https://brain-body-cognition.github.io/phrenic/">phrenic Lab</a>
        <a href="https://brain-body-cognition.github.io/neuroresp/">neuroresp</a>
        <a href="https://brain-body-cognition.github.io/genma-lab/">GenMA Lab</a>
        <a href="https://github.com/brain-body-cognition">GitHub</a>
      </nav>
    </div>
  </div>
  <main class="container">
    <section class="hero">
      <h1>Outputs</h1>
      <p>A catalogue of research publications, datasets, software, presentations and other outputs from Brain, Body &amp; Cognition at the University of Hull, led by <a href="https://shanelindsay.github.io/">Shane Lindsay</a>.</p>
    </section>
    <div class="filter-controls">
      <p class="filter-label" id="type-label">Resource type</p>
      <div id="type-filters" class="filter-bar" role="group" aria-labelledby="type-label">
        <button type="button" class="filter-btn active" data-filter="all" aria-pressed="true">All ({n_all})</button>
        {chr(10).join(type_filters)}
      </div>
      <p class="filter-label" id="stage-label">Publication category</p>
      <div id="status-filters" class="filter-bar" role="group" aria-labelledby="stage-label">
        <button type="button" class="filter-btn active" data-filter="all" aria-pressed="true">All publication categories</button>
        <button type="button" class="filter-btn" data-filter="published" aria-pressed="false">Published ({n_pub})</button>
        <button type="button" class="filter-btn" data-filter="preprint" aria-pressed="false">Preprints ({n_pre})</button>
        <button type="button" class="filter-btn" data-filter="working-paper" aria-pressed="false">Working papers ({n_wp})</button>
      </div>
      <div class="filter-options">
        <p class="filter-count" id="filter-count" aria-live="polite">{n_all} outputs</p>
        <label class="abstract-toggle"><input type="checkbox" id="show-abstracts"> Show abstracts</label>
      </div>
    </div>
{chr(10).join(sections_html)}
  </main>
  <footer class="site-footer">
    <div class="site-footer-inner">
      <p>Entries link to their files, official records and related research where available. See the <a href="about.html">About</a> page for versioning and open-science notes.</p>
      <div class="site-footer-links">
        <a href="https://brain-body-cognition.github.io/">Brain, Body &amp; Cognition</a>
        <a href="about.html">About Outputs</a>
        <a href="https://shanelindsay.github.io/">Shane Lindsay</a>
        <a href="https://github.com/brain-body-cognition">GitHub</a>
      </div>
    </div>
  </footer>
  <script>
  document.addEventListener("DOMContentLoaded", function () {{
    var groups = Array.prototype.slice.call(document.querySelectorAll(".year-group"));
    var typeBar = document.getElementById("type-filters");
    var statusBar = document.getElementById("status-filters");
    var stageLabel = document.getElementById("stage-label");
    var count = document.getElementById("filter-count");
    var abstractToggle = document.getElementById("show-abstracts");
    var abstracts = Array.prototype.slice.call(document.querySelectorAll(".paper-abstract"));
    function syncAbstractToggle() {{
      var opened = abstracts.filter(function (d) {{ return d.open; }}).length;
      abstractToggle.checked = abstracts.length > 0 && opened === abstracts.length;
      abstractToggle.indeterminate = opened > 0 && opened < abstracts.length;
    }}
    abstractToggle.addEventListener("change", function () {{
      var open = abstractToggle.checked;
      abstracts.forEach(function (d) {{ d.open = open; }});
    }});
    abstracts.forEach(function (d) {{ d.addEventListener("toggle", syncAbstractToggle); }});
    syncAbstractToggle();
    var type = "all", status = "all";
    function mark(bar, value) {{
      bar.querySelectorAll(".filter-btn").forEach(function (b) {{
        var active = b.getAttribute("data-filter") === value;
        b.classList.toggle("active", active);
        b.setAttribute("aria-pressed", String(active));
      }});
    }}
    function update() {{
      var publicationEligible = (type === "all" || type === "publication");
      if (!publicationEligible) status = "all";
      statusBar.hidden = stageLabel.hidden = !publicationEligible;
      mark(typeBar, type); mark(statusBar, status);
      var total = 0;
      groups.forEach(function (g) {{
        var visible = 0;
        g.querySelectorAll(".paper-card").forEach(function (c) {{
          var show = (type === "all" || c.getAttribute("data-type") === type) &&
                     (status === "all" || c.getAttribute("data-status") === status);
          c.hidden = !show;
          if (show) visible += 1;
        }});
        total += visible;
        g.hidden = (visible === 0);
      }});
      count.textContent = total + (total === 1 ? " output" : " outputs");
    }}
    typeBar.addEventListener("click", function (event) {{
      if (!event.target.matches(".filter-btn") || event.target.disabled) return;
      type = event.target.getAttribute("data-filter"); status = "all"; update();
    }});
    statusBar.addEventListener("click", function (event) {{
      if (!event.target.matches(".filter-btn") || event.target.disabled) return;
      status = event.target.getAttribute("data-filter"); update();
    }});
  }});
  </script>
</body>
</html>
"""
    (ROOT / "index.html").write_text(index_html, encoding="utf-8")

    # Rebuild catalog.json (clean, backwards compatible)
    catalog_papers = []
    for it in all_items:
        rec = {
            "id": it["id"],
            "resource_type": it["resource_type"],
            "status": it["status"],
            "peer_reviewed": it["peer_reviewed"],
            "edition": it["edition"],
            "year": it["year"],
            "date": it["date"],
            "title": it["title"],
            "authors": it["authors"],
            "doi": it.get("doi"),
            "urls": it["urls"],
        }
        if it.get("accepted_journal"):
            rec["accepted_journal"] = it["accepted_journal"]
        if it.get("number"):
            rec["number"] = it["number"]
            rec["version"] = it["version"]
            rec["license_text"] = "CC-BY-4.0"
            if it.get("license_code"):
                rec["license_code"] = it["license_code"]
            rec["keywords"] = it["keywords"]
        if it["resource_type"] != "publication":
            for key in ("description", "record_state", "source_commit", "license", "keywords", "files", "sources", "related", "source_repository"):
                rec[key] = it[key]
        if it["resource_type"] == "software":
            for key in ("version", "concept_doi", "license_data"):
                rec[key] = it[key]
        catalog_papers.append(rec)

    catalog = {
        "series": "Brain, Body & Cognition Outputs",
        "institution": "University of Hull",
        "lead": "Shane Lindsay",
        "site_url": SITE_URL,
        "repository": "https://github.com/brain-body-cognition/outputs",
        "updated": "2026-12-10",
        "resource_types": RESOURCE_TYPES,
        "outputs": catalog_papers,
        "papers": [rec for rec in catalog_papers if rec["resource_type"] == "publication"],
    }
    (ROOT / "catalog.json").write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Rebuild llms.txt
    llms_lines = [
        "# Brain, Body & Cognition Outputs",
        "",
        "> Publications, datasets, software, presentations, interactive resources and other outputs from Brain, Body & Cognition (University of Hull, led by Shane Lindsay). New working papers and preprints ship as unified HTML, archival PDF, plain Markdown, and BibTeX bundles; earlier published articles are archived as abstract and PDF editions. Dataset records link to files, source provenance and related research.",
        "",
        f"- Outputs index: {SITE_URL}",
        f"- About: {SITE_URL}about.html",
        f"- Structured catalog (JSON): {SITE_URL}catalog.json",
        "- Repository: https://github.com/brain-body-cognition/outputs",
        "",
        "## Outputs",
        "",
    ]
    for it in all_items:
        target = it["urls"].get("markdown") or it["urls"]["html"]
        extra = [f"HTML: {it['urls']['html']}"]
        if it["urls"].get("pdf"):
            extra.append(f"PDF: {it['urls']['pdf']}")
        if it.get("doi"):
            extra.append(f"DOI: https://doi.org/{it['doi']}")
        if it["resource_type"] == "dataset":
            extra.extend([f"CSV: {it['urls']['download']}", f"Source: {it['urls']['source']}"])
        if it["resource_type"] == "software":
            extra.extend([f"GitHub: {it['urls']['source']}", f"Lab: {it['urls']['lab']}", f"All versions DOI: {it['urls']['concept_doi']}"])
        llms_lines.append(f"- [{it['meta_line']}: {it['title']}]({target}): {it['summary_plain']} {' | '.join(extra)}")
    (ROOT / "llms.txt").write_text("\n".join(llms_lines) + "\n", encoding="utf-8")

    # Update one sentence in about.html to document abstract + PDF archive editions clearly
    about_p = ROOT / "about.html"
    about_txt = about_p.read_text("utf-8")
    old_sent = "Each entry pairs a web reading view with an archival PDF, plain Markdown, a BibTeX file, summary tables, open code, and links to interactive tools or explainers where they help."
    new_sent = (
        "New working papers and Quarto manuscripts pair a full web reading edition with an archival PDF, plain Markdown, "
        "a BibTeX file, summary tables, open code, and links to interactive tools or explainers where they help. Earlier "
        "published articles and preprints are archived in the same layout as abstract and PDF editions with copyable citations and DOI links."
    )
    if old_sent in about_txt:
        about_p.write_text(about_txt.replace(old_sent, new_sent, 1), encoding="utf-8")

    print(f"BUILT {len(entries)} backlist pages + rebuilt index.html ({n_all} total: {n_pub} published, {n_pre} preprints, {n_wp} working papers), catalog.json, llms.txt")
    if "--sync-personal" in sys.argv:
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "sync_personal_publications.py"), "--push"],
            check=True,
        )

if __name__ == "__main__":
    main()
