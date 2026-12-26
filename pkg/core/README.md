# core

Relocatable workspace member providing shared value types and content-addressed helpers for assets, snapshots, caching, identity, and queries. Consumers can mount this directory under any name.

## Files

- `assets.luce` — relative UTF-8 asset paths and namespace path mapping
- `cache.luce`, `store.luce` — content-addressed digests and storage helpers
- `identity.luce`, `query.luce`, `snapshot.luce` — identifiers, queries, and snapshot records

## Tests

```sh
luce check pkg/core/
luce test pkg/core/
```
