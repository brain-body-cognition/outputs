#import "working-paper.typ": working_paper

#show: doc => working_paper(
$if(title)$
  title: [$title$],
$endif$
$if(subheading)$
  subheading: [$subheading$],
$endif$
$if(target-article)$
  target_article: [$target-article$],
$endif$
$if(paper-label)$
  paper_label: "$paper-label$",
$endif$
$if(running-author)$
  running_author: "$running-author$",
$endif$
$if(running-title)$
  running_title: "$running-title$",
$endif$
$if(by-author)$
  authors: (
$for(by-author)$
    (name: "$it.name.literal$", affil: none),
$endfor$
  ),
$endif$
$if(affil-lines)$
  affiliations: (
$for(affil-lines)$
    (id: none, name: "$it$"),
$endfor$
  ),
$endif$
$if(paper-date)$
  date: "$paper-date$",
$endif$
$if(paper-doi)$
  doi: "$paper-doi$",
$endif$
$if(abstract)$
  abstract: [$abstract$],
$endif$
$if(keywords)$
  keywords: ($for(keywords)$[$it$]$sep$, $endfor$),
$endif$
  doc,
)
