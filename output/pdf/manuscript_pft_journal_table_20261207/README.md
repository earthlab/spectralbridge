# Table S1 — unified journal supplementary table

`table_s1_pft_with_landsat.pdf` contains one monochrome, journal-style table with
all 25 category/representation rows, including real Landsat. It uses grouped
representation labels, minimal horizontal rules, no vertical rules and clearly
separated recall columns. The single-page PDF is 7.2 inches wide with minimum
11 pt type.

`table_s1_pft_with_landsat.tex` is editable LaTeX source using booktabs, multirow
and tabularx. It has not been compiled here because pdflatex is unavailable; the
delivered PDF was generated with ReportLab and rendered/inspected independently.
`table_s1_values.csv` preserves full numerical precision, explicit sampling units
and display strings. Reproduce using the bundled document Python (ReportLab):

```bash
/Users/tuff/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 examples/publication_figures/journal_pft_table.py
```

The table reads the frozen combined SI summary in place and verifies its hash
against the existing artifact manifest. No tests/models are refitted and source
figures/tables are not overwritten. Landsat n counts spatial patches, rather
than its underlying pixels; its held-domain recall is not reported and remains
a dash. Landsat patch recall retains correct/tested counts. Notes preserve the
provisional-reference and differing-validation-protocol limitations.
