# Export templates

Styling hooks for `export_pkg.render`, all optional:

- `marp.css` — Marp theme, passed via `--theme`.
- `reference.pptx` / `reference.docx` — drop a pandoc reference doc here
  (e.g. saved from a real talk/doc of yours) and pandoc will copy its
  styles into pptx/docx exports. Create one with:
  `pandoc -o reference.pptx --print-default-data-file reference.pptx`
  then edit the master slides in LibreOffice.
- `deck-theme/docs-light.css` — optional stylesheet for the document route
  (`--format html|pdf`: pandoc `--css`, then headless Chrome for the PDF).
  Without it the documents use pandoc's default styling.
