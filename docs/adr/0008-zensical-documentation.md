# ADR-0008: Build the documentation with Zensical

- Status: Accepted for the local prototype in issue #30

## Decision

Keep the website's Markdown source in `docs/` and use the native Zensical theme.
Build generated files into the ignored `site/` directory. Exclude planning and
other repository documents from the prototype until they are ready for the site.

Lock Zensical in its own documentation dependency group. Docs commands use
Python 3.12. The game continues to support Python 3.10 and newer.

## Consequences

Contributors can build and preview the docs locally with uv. The same Markdown
files can be built for GitHub Pages when publishing is configured in a later phase.
