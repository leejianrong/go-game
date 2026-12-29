# ADR-0009: Publish the documentation on GitHub Pages

Supersedes the local-only publishing setup in ADR-0008. Zensical, the locked
documentation group, and the local preview carry forward from that decision.

## Decision

Use the GitHub Actions publishing source for GitHub Pages. Run the strict
Zensical build on every pull request. Upload the generated `site/` directory as
a Pages artifact on pushes to `main` or manual runs from `main`. A separate job
deploys that artifact to the `github-pages` environment.

## Consequences

The repository owner must select GitHub Actions as the publishing source. The
`docs` build check is available for the owner to require in `protect-main`.
Only the deployment job has permission to publish. The generated files stay
outside Git, and the site uses the repository's `/go-game/` project path.
