// Canonical single-column screen-friendly Preprint & Working Paper template
// for Quarto + Typst (Shane Lindsay house style; adapted from SleepGen layout).

#let working_paper(
  title: none,
  subheading: none,
  target_article: none,
  paper_label: "Working Paper",
  running_author: none,
  running_title: none,
  authors: (),
  affiliations: (),
  date: none,
  doi: none,
  abstract: none,
  keywords: (),
  body,
) = {
  let serif = ("Libertinus Serif", "Georgia", "Liberation Serif")

  set document(title: if title != none { title } else { paper_label })
  set page(
    width: 190mm,
    height: 260mm,
    margin: (x: 21mm, top: 17mm, bottom: 17mm),
    numbering: "1",
    number-align: right,
    header: none,
  )
  set text(font: serif, size: 10.4pt, lang: "en", region: "GB", fill: black)
  set par(justify: true, leading: 0.60em, spacing: 0.78em)
  set heading(numbering: none)

  show heading: set par(first-line-indent: 0pt)
  show figure: set par(first-line-indent: 0pt)
  show table: set par(first-line-indent: 0pt)
  show raw.where(block: true): set par(first-line-indent: 0pt)
  show list: set par(first-line-indent: 0pt)
  show enum: set par(first-line-indent: 0pt)
  show heading.where(level: 1): set block(above: 15pt, below: 7pt, sticky: true)
  show heading.where(level: 1): set text(size: 12pt, weight: "bold")
  show heading.where(level: 1): set align(center)
  show heading.where(level: 2): set block(above: 16pt, below: 7pt, sticky: true)
  show heading.where(level: 2): set text(size: 10.8pt, weight: "bold")
  show heading.where(level: 3): set block(above: 16pt, below: 6pt, sticky: true)
  show heading.where(level: 3): set text(size: 10.4pt, weight: "bold", style: "italic")

  show link: set text(fill: black)
  show "al.'s": "al.\u{2019}s"
  show raw: set text(fill: luma(35), size: 8.6pt)
  show quote.where(block: true): it => block(
    width: 100%,
    fill: luma(248),
    stroke: (left: 2pt + luma(140)),
    inset: (x: 11pt, y: 8pt),
    above: 10pt,
    below: 10pt,
    {
      set par(first-line-indent: 0pt, justify: true, leading: 0.6em)
      set text(size: 9.8pt)
      it.body
    },
  )

  show table: set text(size: 8.4pt)
  show table: set par(justify: false, leading: 0.48em)
  set table(
    inset: (x: 4.5pt, y: 3.8pt),
    stroke: (x, y) => (
      top: if y == 0 { 0.8pt + black } else if y == 1 { 0.45pt + black } else { none },
      bottom: 0.45pt + luma(220),
    ),
  )
  show figure.where(kind: table): set figure.caption(position: top)
  show figure.caption: set text(size: 8.8pt)
  show figure.caption: set align(left)
  show figure.caption: set par(justify: true, first-line-indent: 0pt, leading: 0.52em)
  show figure.caption: it => [
    #strong[#it.supplement #context it.counter.display(it.numbering).]#h(0.35em)#it.body
  ]
  show figure: set block(above: 11pt, below: 11pt)
  show figure.where(kind: table): set block(below: 8pt)
  show figure.where(kind: image): set figure(placement: auto)

  // Modest identification line (plain, no decorative middle-dots)
  let id_line = paper_label
  if date != none { id_line = id_line + ", " + date }
  if doi != none { id_line = id_line + ", " + doi }
  text(size: 8.2pt, style: "italic", fill: luma(50))[#id_line]
  v(8pt)

  // Title
  if title != none {
    block[
      #set par(justify: false, leading: 0.52em)
      #text(font: serif, size: 18.5pt, hyphenate: false, weight: "bold", fill: black)[#title]
    ]
    if subheading != none {
      v(4pt)
      block[
        #set par(justify: false, leading: 0.52em)
        #text(font: serif, size: 11pt, fill: luma(55))[#subheading]
      ]
      v(8pt)
    } else {
      v(10pt)
    }
  }

  // Authors and affiliations
  if authors.len() > 0 {
    let author_items = authors.map(a => {
      if "affil" in a and a.affil != none { [#a.name#super[#a.affil]] } else { [#a.name] }
    })
    text(size: 10.2pt)[#author_items.join(", ", last: " and ")]
    v(4pt)
  }
  if affiliations.len() > 0 {
    text(size: 8.7pt, fill: luma(40))[
      #for af in affiliations [
        #if "id" in af and af.id != none [#super[#af.id]]#af.name #linebreak()
      ]
    ]
    v(8pt)
  }

  // Target article reference (for commentaries)
  if target_article != none {
    block(
      width: 100%,
      inset: (left: 8pt, top: 3pt, bottom: 3pt),
      stroke: (left: 1.5pt + luma(165)),
    )[
      #set par(first-line-indent: 0pt, justify: false, leading: 0.5em)
      #text(size: 8.6pt, fill: luma(40))[#strong[Target article:] #target_article]
    ]
    v(8pt)
  }

  // Abstract
  if abstract != none {
    align(center)[#text(size: 9.2pt, weight: "bold")[Abstract]]
    v(4pt)
    block(inset: (x: 4mm))[
      #set par(first-line-indent: 0pt, justify: true)
      #text(size: 9.6pt)[#abstract]
    ]
    if keywords.len() > 0 {
      v(4pt)
      block(inset: (x: 4mm))[
        #set par(first-line-indent: 0pt)
        #text(size: 8.8pt)[#emph[Keywords:] #keywords.join(", ")]
      ]
    }
    v(12pt)
  }

  // Body with first-line paragraph indents
  set par(first-line-indent: (amount: 1.2em, all: true))
  body
}
