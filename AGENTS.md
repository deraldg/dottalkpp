# Rules for agents working on this repo (dottalkpp.com)

**Never push to `main`.** A push to `main` deploys https://dottalkpp.com live
within about a minute (`.github/workflows/deploy-pages.yml`). Work on a branch,
open a pull request, and leave the merge to the owner (member.derald), who
reviews the change locally first.

This is enforced (owner ruling 2026-12-08):

- GitHub ruleset on `main`: pull request required, no force-push, no deletion,
  no bypass list. Every agent here pushes with the owner's credentials, so a
  bypass for the owner would be a bypass for every agent.
- Local `pre-push` hook in `D:\dev\dottalkpp-lean\.git\hooks\` refuses a push to
  `main`. Hooks are not versioned: re-create it on a new clone.

Also:

- Do not merge your own pull request, even though the credentials would allow it.
- Preview before proposing: `python -m http.server 8080 -d d:/dev/dottalkpp-lean`.
- Edit `build_lean_site.py`, not the generated HTML. Refresh `engine-facts.json`
  from the engine tree (`tools/reports/regression_index.py`); never hand-edit it.
- `D:\dev\x64base-site` (x64base.com) is a read-only source of facts for this site.
