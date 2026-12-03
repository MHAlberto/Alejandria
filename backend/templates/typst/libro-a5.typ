// Entrada de configuración para el escritor Typst de Pandoc.
#let conf(
  title: none,
  subtitle: none,
  authors: (),
  lang: "es",
  doc,
  ..options
) = {
  let author-line = authors.map(author => author.name).join([, ])
  let author-name = sys.inputs.at("author", default: "")
  let with-index = sys.inputs.at("index", default: "true") == "true"
  let ink = rgb("#333333")

  set document(title: title, author: if author-name == "" { () } else { (author-name,) })
  set page(paper: "a5", margin: (top: 22mm, bottom: 22mm, inside: 24mm, outside: 20mm))
  set text(font: "DejaVu Serif", size: 10.5pt, lang: lang, hyphenate: true)
  set par(justify: true, leading: 0.7em, first-line-indent: 1.4em)
  show footnote.entry: set text(size: 8pt)
  show quote.where(block: true): set block(inset: (left: 1.2em))
  show quote.where(block: true): set text(style: "italic", size: 9.5pt)
  page(header: none, footer: none, numbering: none)[
    #set par(justify: false, first-line-indent: 0pt)
    #set text(hyphenate: false)
    #align(center + horizon)[
      #if authors.len() > 0 [
        #text(size: 9pt, tracking: 0.2em, fill: ink)[#upper(author-line)]
        #v(16mm)
      ]
      #text(size: 20pt, tracking: 0.08em, weight: "medium")[#title]
      #if subtitle != none [
        #v(5mm)
        #emph(subtitle)
      ]
    ]
  ]

  if with-index {
    page(header: none, numbering: "i")[
      #counter(page).update(1)
      #set par(justify: false, first-line-indent: 0pt)
      #outline(title: [Índice], depth: 2, indent: 1.2em)
    ]
  }

  set page(numbering: "1", header: context {
    let physical = here().page()
    let opener = query(heading.where(level: 1)).any(item => item.location().page() == physical)
    if not opener {
      set text(size: 8pt, fill: rgb("#666666"), hyphenate: false)
      if calc.even(physical) {
        align(left, upper(author-line))
      } else {
        align(right, emph(title))
      }
    }
  })
  counter(page).update(1)
  show heading.where(level: 1): it => {
    pagebreak(weak: true, to: "odd")
    block(sticky: true, width: 100%, above: 16mm, below: 8mm,
      align(center, text(size: 14pt, weight: "bold", tracking: 0.08em, fill: ink)[#upper(it.body)]))
  }
  show heading.where(level: 2): set align(center)
  show heading.where(level: 2): set text(size: 11pt)
  doc
}
