# AegisAI Dataset Card

- **Dataset Hash (SHA-256)**: `9202f19d0cbffbfea00b297a9cf3a0a581d3ba085bdc3da47e1f57836325aacb`
- **Generator Version**: `1.0.0`
- **Schema Version**: `1.0.0`
- **Seed**: `42`
- **License**: `Apache-2.0` (100% synthetic & authored fictional invoices)
- **Excluded Records (dedup/near-dup)**: `0`

## Split Counts
- `train`: 1395 (sha256: `ad0b47721c823536...`)
- `val`: 300 (sha256: `85bf14e8b4573b03...`)
- `test`: 225 (sha256: `1710fe16714535e8...`)

## Difficulty Distribution
- `train`: {'easy': 558, 'hard': 281, 'medium': 436, 'challenge': 120}
- `val`: {'easy': 128, 'hard': 72, 'medium': 100}
- `test`: {'hard': 44, 'easy': 91, 'medium': 90}

## Leakage & Freeze Policy
- Splits are strictly grouped by `template_group` prior to any teacher calls or augmentation.
- Zero group overlap and zero normalized-text overlap enforced by `verify_no_split_leakage`.
- Test split (225 records) is frozen; IDs digest: `d9128b08eb42bd64...`.
