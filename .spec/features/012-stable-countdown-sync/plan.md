# Implementation Plan

CountdownWorkspace preserves cards by ID and skips polling while already loading or
editing. WorkspaceShell retains content when refreshing the same identity. useResource
provides opt-in preservation; identity changes clear the data as before.
Reload errors display a message without unmounting the preserved content.

Tests with delayed responses and component identity; coverage >=95% in modified
code. Nuxt build, typecheck and tests through uv in Docker on Jatobá.
Do not change styles or action sequences, or write to the family's server.
