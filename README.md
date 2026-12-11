# cfgmerge

Layered JSON config merger: a bash entry point (`bin/cfgmerge`) over a small Python merge core. Built for dns record sets that ship a base file plus per-host overlays.

## Why

Stacks accumulate `base.json` plus a few environment overlays. One-off `jq` calls handle a single merge, but ordering, deep merges and TOML defaults end up in throwaway scripts.

## Behaviour

- Deep merge: objects merge recursively, later layers win on scalar keys.
- Arrays are replaced, not concatenated, so record lists stay predictable.
- A `null` in an overlay deletes the key from the merged result.
- `-t defaults.toml` loads TOML defaults before any JSON layer.
- Invalid JSON exits 2 and names the failing file.
- Output keys are sorted; two-space indent unless `--compact`.

## Usage

```sh
bin/cfgmerge -t lib/defaults.toml zones/base.json zones/prod.json -o merged.json
```

Sample output for a small zone:

```json
{
  "records": [
    { "name": "api", "ttl": 300, "type": "A" }
  ],
  "resolver": { "retries": 3, "timeout_ms": 800 }
}
```

## Caveats

- No JSON5, comments or trailing commas.
- TOML defaults need Python 3.11+ (`tomllib`); older interpreters warn and skip them.
- Layer order is argument order, left to right.

## Tests

```sh
tests/run.sh
```
