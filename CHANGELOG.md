# Changelog

## 1.1.0 — 2026-12-20

### Upgrade notes (output fields renamed)

If anything reads the tools' JSON output directly, update these field names:

| Tool | Before (1.0.x) | Now (1.1.0) |
|---|---|---|
| `culture_brief` | `positioning.hofstede` (numeric scores) | `positioning.value_orientation` (bands: very low … very high) |
| `culture_gap_analysis` | `hofstede_flags` (gaps ≥ 25 points, `delta`) | `value_flags` (gaps ≥ 2 bands, `band_delta`, plus `meaning`) |

Tool names, parameters and the `/culture` command are unchanged. Agents that only
read the output as text need no changes.

### Changed
- **Data:** published third-party value scores replaced with the authors' own 1–5
  value bands under plain-language names (hierarchy, individualism, achievement,
  uncertainty, long_term, indulgence). Provenance rewritten; independence statement added.
- **Gap headlines** now use each scale's own poles, e.g.
  `Trusting: relationship-based trust (you, 90) → task-based trust (host, 25)`.
  The old wording ("LESS trusting") could be misread as "the host trusts less".
- **Wording:** absolute or stereotype-style statements about people softened into
  tendencies; index-ranking claims removed; the wasta note now points to anti-corruption law.
- **Skill:** the playbook's description now says what it does and when to use it,
  so the agent picks it up more reliably.

### Added
- `top_actions` in `culture_gap_analysis`: the three most important adaptation moves first.
- `meaning` on every value flag: what the difference means and what to do.
- Home-side synthesis: `decision_pace_home`, `feedback_style_home`.
- New tasks: **gift** (gift giving) and **hiring**, each with its own weighting and advice.
- `/culture-gap <home> <host> [task]` command.
- Country input in local scripts (Lao, Thai, Khmer, Burmese, Chinese, Japanese,
  Korean, Hindi, Russian), ISO codes (SG, JPN, LAO…), and Kampuchea, Siam, ROC, Bharat, Pilipinas.
- Group search in `culture_countries`: ASEAN, Gulf, LatAm, Scandinavia, DACH, Europe, Africa, Asia.

### Fixed
- `/culture` now accepts multi-word countries (`/culture United States`,
  `/culture South Korea negotiation`); previously only the first word was read.
- `culture_countries` now finds "southeast asia", "south asia", "middle east" and
  "latin america" (previously 0 results).
- Task detection matches whole words: "a", "on" or "ideal partner" are no longer read as negotiation.
- **Same-side gaps:** when both cultures lean the same way on a scale (for example Laos 90
  and Japan 70 on Trusting, both relationship-based), the advice used to describe the
  opposite culture ("dinners do not substitute for credentials"). It now describes a
  difference of degree ("the host is more task-based than you") with matching advice.
  This corrects the advice in many country pairings.

## 1.0.1
- Neutral wording for low-risk gaps; extrapolation note for home or host; README demo and prompts.
