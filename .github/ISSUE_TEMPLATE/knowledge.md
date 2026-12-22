---
name: Correction or new knowledge
about: Correct a fact, add a source, gap or concept to the bundle
labels: documentation
---

## What do you want to change

<!-- Concept/file in references/ or a new topic. -->

## Source

<!-- URL, commit, document or measurement (describe how to reproduce). -->

## Type of evidence

- [ ] Document/SDK/header (cite file/version/chapter)
- [ ] Open source project code/docs (cite repo/commit/path)
- [ ] Own measurement (describe instrument, version and result)
- [ ] Text/structure fix (no factual change)

## What has not been measured yet

<!-- Gaps that should be explicit in the concept. -->

## Checklist

- [ ] I read `AGENTS.md` and `NOTICE.md`; I did not include SDK/firmware/ROM/secrets.
- [ ] I updated `sources`, links, `index.md`, `references/index.md` and `log.md` if applicable.
- [ ] I ran `python3 scripts/okf_lint.py`.
