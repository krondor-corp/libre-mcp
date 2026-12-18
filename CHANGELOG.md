# Changelog

All notable changes to this project are documented here.

## [0.3.1] - 2026-12-18

### Bug Fixes

- Style_cells color default, dropdowns, sheets, rows/cols, and lock errors (KRO-372) (#43)

### Ci

- Build the macOS release on macos-latest (macos-14 runner retired) (#41)

## [0.3.0] - 2026-12-09

### Bug Fixes

- Rm before cp in make install so macOS doesn't kill the binary
- Retry window mapping in live mode, drop bridge-killing toFront() (#35)
- Probe bridge health before tearing down on fatal doc errors (#36)

### Documentation

- Mark Impress read supported; keep wiki free of source internals
- Rewrite the live-editing page in plain language

### Features

- Register two MCP servers — libre (installed) + libre-dev (source)
- Impress graphics — backgrounds, gradients, text boxes, shapes, images
- Rich Writer tools, live/visible mode, and per-doc show control
- Calc formatting + formula reading
- Optimistic-concurrency guard so live edits aren't clobbered
- Read_slide tool + carve live-editing into its own wiki page
- Make live mode the default when a display is available (#39)

### Ci

- Drop Intel macOS from the release matrix (macos-13 runners retiring)

## [0.2.0] - 2026-06-29

### Bug Fixes

- Graceful errors in `libre-mcp update`
- Rust accent in the manual dark-theme block too
- Match dark-mode accent to the light rust (16 85% 42%)

### Documentation

- Document RELEASE_PAT setup steps in RELEASES.md
- Focus README on install + usage, move dev details to wiki
- Add "connect it to your coding tool" section to README
- Add acknowledgements section to README
- Rework wiki (confit layout, light/dark, logo) and slim docs
- Reshape wiki logo into an "L" (pixel grid, amber)
- Rust accent theme + tonal rust L logo
- Surface presentation / PowerPoint (.pptx) support
- Make llms.txt the agent usage guide; add /docs maintenance skill
- Adopt the AGENTS.md standard
- Drop CLAUDE.md symlink; AGENTS.md is read natively
- Add LibreOffice/UNO + MCP reference links
- Drop the Reference section from the Tools page
- Encode cross-agent portability (AGENTS.md + SKILL.md standards)
- Drop the test-libre-mcp skill; fold essentials into AGENTS.md/README

### Features

- Standalone binary packaging, self-update, confit-style releases
- Impress tools — build and edit presentations
- Hot-reload the UNO worker in debug mode; collapse run/dev scripts
- Hot-reload the tool surface in debug mode (tools/list_changed)

### Refactor

- Adopt the env.sh server-script pattern (krondor convention)

### Testing

- Cover the MCP stdio path in pytest; remove dev/client.py

### Build

- Make install builds+installs the binary; make sync for deps

