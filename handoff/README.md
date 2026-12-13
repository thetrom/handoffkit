# handoff/

This folder is empty in the kit repository.

In a product repository, the `handoff-start` skill copies the templates here and fills in `manifest.yaml`. You can also do it by hand:

```sh
cp -r templates/. handoff/
```

Then:

- Delete the "## Fictional example" section at the end of each copied record. The examples stay in `templates/`.
- Fill in `handoff/manifest.yaml`, including `stage`.
- Delete `handoff/B3-decisions/ADR-0000-template.md` once you have written or imported your first decision.
