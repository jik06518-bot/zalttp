# Patch analysis

Only use the declared base for each BPS. [The complete interval index](ranges.json.gz) contains half-open PC ranges indexed by patch SHA-256 and an expansion entry. Decompress as gzip JSON. Diagnostic comparisons never write back to the base.

| Input | Comparison | Decision |
|---|---|---|
| Redux BPS | USA, 414 changed source positions diverge from Persian Full | Already incorporated. Preserve Redux layout and fast hooks |
| Retranslation Redux | USA, 34,466 divergent positions | Excluded to protect Persian text and scripts |
| DX 1.6 | USA, 217,924 divergent positions | No wholesale application |
| Optional Redux IPS | Candidate base Redux. IPS lacks a source hash | Inspect changes only. Exclude unrelated damage, timing, theft and resource options |
| Original HUD IPS | Candidate base USA per upstream readme | Conflicts with Redux dashboard. Excluded |
| Alternate hair, Art Accurate, Minish | Private inputs. Verified identifiers are in tools/skin_pack.py | Retain the earlier isolated sheets and palette extraction |
| Parallel Worlds | Existing checked private sheet source | Existing player only. No maps, code or story imported |
| Extra ZSPR | Header offsets, type, sheet length and color lengths validated | Slots DD–DF. Never load executable bytes from a sprite |
| Other hacks | No independently verified base and asset permissions | No imported content |

Counts compare changed positions within the shared source length, excluding expansions. They measure byte divergences, not independent bugs. IPS diagnostic intervals are estimates for headerless images, including candidate extension sizes. The four archived backup IPS files were catalogued without applying them. No external patch is stacked on Ultimate. Code generation checks occupied bank regions, atlas limits and header checksums. Assembly placement is in src/asm/appearance.asm.
