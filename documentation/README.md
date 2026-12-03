# Baby Buddy 3 documentation

Independent English user guide for this fork. All site content, images and
configuration are in this directory. The existing `docs/` and root `mkdocs.yml`
remain independent.

From the repository root:

```sh
uv sync --frozen
uv run mkdocs build --strict --config-file documentation/mkdocs.yml
uv run mkdocs serve --config-file documentation/mkdocs.yml --dev-addr 127.0.0.1:8035
```

The generated `documentation/site/` is ignored by Git. See
[publishing instructions](docs/publishing.md) before deploying. No deployment
is triggered by creating or building these files.

Screenshots must show the current workflow with synthetic records. Never reuse
a screenshot merely because its filename matches a menu. Check the navigation,
labels and actions against current source and record provenance in
[screenshots.md](docs/screenshots.md).
