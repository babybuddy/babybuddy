# 045 — Tasks

- [x] Read project instructions, templates and relevant specifications.
- [x] Inspect current web/app menus and identify obsolete navigation images.
- [x] Write separate English guide, units/compatibility and source-based changelog.
- [x] Create independent MkDocs configuration and publishing instructions.
- [x] Generate new English app previews on Jatobá in Docker.
- [x] Capture current web menus using a disposable synthetic SQLite database.
- [x] Inspect all selected images and validate the generated documentation.
- [x] Record build, links, browser results and final scope.

## Evidence

- Jatobá host: `jairo-Jatoba`; isolated copy
  `builds/babybuddy-for-android/documentation-20261201`.
- Flutter image: `babybuddy-flutter:3.38.3`, image ID
  `sha256:10e5e4b9eec13fa5b1b6c613f30054326b4f2c040f6f8fe26306c54b1992cd2d`.
- Existing navigation/milestone preview tests: four passed; subsequent English
  fixture-label refresh: two navigation previews passed. No APK build/device test.
- Original sibling app sources unchanged. Previews used current source in a
  separate copy with locale/fixture-only changes.
- Web: isolated settings/database under `/tmp`, backend 8025/frontend 3025.
  Current source copied to a separate Nuxt directory to avoid the running dev
  server's build lock. No family database was used or modified.
- Captures taken too early initially showed the previous route; replaced after
  separate render/observation steps and inspected saved images.

## Validation

- `uv run mkdocs build --strict --config-file documentation/mkdocs.yml`: passed.
- Local HTML audit through `uv run python`: 568 links/assets/anchors across
  14 generated HTML pages (including 404); zero missing targets. No `.env` files.
- Browser review on port 8035: home, app menu and web menu pages; navigation,
  headings and rendered screenshots inspected. This is not a full responsive
  or theme audit of the application.
- All 27 selected images visually inspected: 20 current web captures and seven
  current Flutter widget previews. Synthetic journal note content retains its
  fixture language; application navigation is English.
- Deliverable: 13 English Markdown pages, independent configuration and assets.
- `git diff --check`: passed for documentation and feature specification scope.
  Unit coverage: not applicable; documentation/configuration/assets only.
  No commit, push, GitHub Pages deployment or GitHub issue publication.

## Publication follow-up — 2026-12-01

- User authorized GitHub Pages publication and using the guide in PR #1202.
- `uv run mkdocs gh-deploy --strict --config-file documentation/mkdocs.yml --remote-name origin --remote-branch gh-pages`: succeeded.
- Remote `gh-pages`: `1f6e0a3e9587110c2a0228a703a21bb87e1c6a14`.
- Public URL initially returns 404; repository Pages activation pending.
- GitHub connector lacks Pages administration, `gh` is unavailable and browser
  is signed out. Asked the user to select `gh-pages` and `/(root)` in Pages settings.
- Local upstream draft now references current guide and replaces obsolete images.
- PR #1202 reference will be posted after public URL verification; the guide's
  current fork scope is broader than the PR head `344d70e6`.

- Follow-up: GitHub Pages became available automatically after publication;
  manual activation is no longer needed. Home, app guide, units guide and overview
  image returned HTTP 200 and home HTML has the expected guide title.
- Posting the guide reference to upstream PR #1202 failed: GitHub connector
  returned HTTP 403, Resource not accessible by integration. No comment was posted.
  Existing application branches were not pushed. Prepared text is saved locally.

## Reports and milestones showcase — 2026-12-01

- Removed the app-download-link editorial task as requested; wiki remains the draft.
- Added report/PDF highlights and a dedicated milestone page to the published guide.
- Added five current web images and four rendered PDF page images.
- PDF produced by existing application service against isolated synthetic SQLite;
  all six pages visually inspected. No production worker/queue validation claimed.
- Wiki reread confirms new sections and preserved unit compatibility discussion.
- Strict MkDocs build passed; 653 local links/assets/anchors validated.
- Documentation-only change: no production executable behavior changed.
