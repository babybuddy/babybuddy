# 045 — Technical Plan

Use the repository's existing locked MkDocs/Material dependencies through `uv`.
Keep all new site inputs within `documentation/docs`, with a separate config
and ignored build output. Preserve existing docs and unrelated concurrent edits.

Inspect web catalog/sidebar/workspace routing, app care navigation, account
actions, report catalog and unit boundaries. Explain observable user workflows
without presenting all source snapshots as deployed releases.

Render a disposable SQLite-backed web preview using current Nuxt source.
Generate app previews from current Flutter tests in Docker on Jatobá. Translate
fixture labels only in the isolated copy. Inspect saved assets before embedding.

No Django model, API, dependency direction, authentication or deployment
contract changes. Documentation depends on inspected source; application code
does not depend on this site. Validate with strict MkDocs build, generated-link
checks and browser review. Record limited screenshot/test scope explicitly.
