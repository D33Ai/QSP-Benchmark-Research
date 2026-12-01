# Manuscript

[Read the paper](paper.pdf) or inspect the [LaTeX source](paper.tex). This preprint accompanies the verified sparse-partition experiment. The original observations and the supplementary publication check are labeled separately.

To rebuild on a standard TeX Live installation, keep the sibling `figures/` directory in place and run from this directory:

```sh
pdflatex -interaction=nonstopmode -halt-on-error paper.tex
pdflatex -interaction=nonstopmode -halt-on-error paper.tex
```

The second pass resolves equation and bibliography references. The figure uses the supplied vector PDF. Its plotting source is in the [figures directory](../figures/).
