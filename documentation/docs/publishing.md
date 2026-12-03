# Publish on GitHub Pages

This guide has its own configuration and source directory. The root `mkdocs.yml`
continues to describe the existing documentation; do not use it to build this site.

## Build and preview

From the Baby Buddy repository root:

```sh
uv sync --frozen
uv run mkdocs build --strict --config-file documentation/mkdocs.yml
uv run mkdocs serve --config-file documentation/mkdocs.yml --dev-addr 127.0.0.1:8035
```

Open `http://127.0.0.1:8035/babybuddy/` if the preview uses the configured project
subpath, or use the URL printed by MkDocs. Output goes to `documentation/site/`.
Only `documentation/docs/` is included as content; local environment files and
the existing issue draft outside that directory are not site inputs.

## Deploy the project site when ready

The configured target is `https://jairomr.github.io/babybuddy/`. The site was published and its home page, app guide, units guide and overview
image returned HTTP 200 on 2026-12-01. Confirm `origin` points
to `jairomr/babybuddy` and review the built site before deploying.

```sh
uv run mkdocs gh-deploy --strict --config-file documentation/mkdocs.yml --remote-name origin --remote-branch gh-pages
```

This command publishes generated files to `gh-pages`. Configure repository
**Settings → Pages** to serve that branch's root. It updates that branch's site,
so confirm it is the intended documentation destination. The initial publication used this command on 2026-12-01.

For a separate `jairomr.github.io` repository or another path, change `site_url`
and choose the corresponding destination before publishing. Do not assume the
project-site command should overwrite the account's root website.

See [MkDocs deployment documentation](https://www.mkdocs.org/user-guide/deploying-your-docs/)
for deployment mechanics.
