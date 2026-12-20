# global-business-culture (Hermes plugin)

Cross-cultural business intelligence for Hermes Agent: **country culture briefs** and
**home-vs-host gap analysis** computed deterministically from bundled research data —
8 Culture Map-style scales, 6 value-orientation bands, GLOBE clusters and the
Lewis model, all encoded as the authors' own estimates, — plus practitioner field notes, including deep ASEAN/frontier-market
coverage (Laos, Cambodia, Myanmar).

This is data + arithmetic, not prompt text: the gap analysis ranks the exact scale
distances between two cultures, names the misread each gap produces, and prescribes
adaptation moves — the same inputs, every time, fully offline.

## See it in action

![Demo: a Lao exec preparing to negotiate with an Australian buyer gets ranked cultural gaps and three top actions; then /culture-gap typed with Lao and Japanese names shows top actions and value differences for Laos → Japan](assets/demo.gif)

*Condensed replay of real v1.1.0 output: `culture_gap_analysis` (Laos → Australia, negotiation),
then `/culture-gap ລາວ 日本 first meeting`.*

## Try these prompts

Install, then paste any of these into Hermes. Each one triggers a real tool call
(the tool and task are shown so you can see what runs).

**1. Studying in Australia** — `culture_gap_analysis` · Laos → Australia · *email/communication*

> I'm a Lao professional applying for a master's scholarship in Australia. I need to
> email a potential supervisor and then do a video interview with the admissions panel
> next week. How will my communication style be read, and what should I change?

**2. Inviting Australian mining companies to Laos** — `culture_gap_analysis` · Laos → Australia · *first meeting*

> My team is inviting Australian mining companies to visit Laos and explore copper,
> gold and potash opportunities. We've never hosted Australian mining executives.
> How will they expect the first meeting to run, and what are they likely to misread about us?

**3. Cross-border trading partnership** — `culture_gap_analysis` · Laos → Australia · *negotiation*

> I run a Lao coffee export company and want to sign a distribution partnership with an
> Australian importer. Prepare me for the negotiation: where will our styles clash on
> trust, disagreement and deadlines, and how do I adapt?

Swap in any of the 57 supported economies (try Thailand, China, Vietnam, Japan), use
`/culture Australia first meeting` for an instant one-country brief, or
`/culture-gap Laos Australia negotiation` for the top actions in one line.

## Tools

| Tool | What it does |
|---|---|
| `culture_brief(country, task?)` | Structured brief: positioning, trust currency, decision path, communication, contract treatment, etiquette, taboos, country highlights, task-specific advice. |
| `culture_gap_analysis(home_country, host_country, task?)` | **Top 3 actions** first, then ranked cultural distance: 8 Culture Map-style scale gaps (delta, risk level, task-weighted), misread risk + adaptation per gap, value-orientation flags with what each difference means, and a home-vs-host synthesis. |
| `culture_countries(query?)` | Coverage list / search by country, region or group (`southeast asia`, `ASEAN`, `middle east`, `europe`). 57 economies. |

Tasks: negotiation, first meeting, management/feedback, email/communication, payment
collection, gift giving, hiring, business trip.

Also registers:

- `/culture <country> [task]` — instant in-session brief (`/culture South Korea negotiation`)
- `/culture-gap <home> <host> [task]` — top actions and biggest gaps
  (`/culture-gap Laos Australia negotiation`, `/culture-gap United States to Japan first meeting`)
- skill `global-business-culture:business-culture-playbook` — practitioner playbook
  (stalled-deal diagnosis, first-visit sequencing, within-country calibration,
  frontier-market overlay)

Country names resolve flexibly:

- common aliases: USA, UK, UAE, Korea, Holland, Czech Republic, Burma, Lao PDR, PRC,
  HK, KSA, RSA, Türkiye, Kampuchea, Siam…
- ISO codes: SG, JP, TH, VN, LA, KH, MM, JPN, KOR, LAO…
- local scripts: ລາວ, ໄທ, ไทย, កម្ពុជា, မြန်မာ, 中国, 日本, 한국, भारत…

## Install

```bash
hermes plugins install pswong661-eng/hermes-global-business-culture
```

Or drop the repo into `~/.hermes/plugins/global-business-culture` and restart.

## Design guarantees

- **Offline & deterministic**: no network calls, no env vars, no Python
  dependencies beyond the standard library, no filesystem writes. Enterprise-safe.
- **Never raises**: every handler returns JSON — success or structured error with
  suggestions.
- **Honest data**: scale positions are approximations distilled from the published
  frameworks; countries not in the original datasets (Laos, Cambodia, Myanmar) are
  extrapolated from GLOBE-cluster neighbours and flagged `extrapolated` in output.
  Cultural data is directional orientation, not measurement; verify time-sensitive
  facts (holidays, visa rules) separately.

## Upgrading

See [CHANGELOG.md](CHANGELOG.md). v1.1.0 renames two output fields
(`hofstede` → `value_orientation`, `hofstede_flags` → `value_flags`).

## Test

```bash
python -m pytest tests/ -q
hermes plugins doctor . --ci
```

## Data provenance & license

Scale positions and value bands are the authors' own approximate estimates. They draw
on published cross-cultural research (Erin Meyer, *The Culture Map*, PublicAffairs,
2014; the GLOBE leadership studies; Richard Lewis's culture-type model; and the wider
value-dimension literature) plus practitioner field work in Southeast Asian and
frontier markets. The value-orientation layer uses five bands (very low to very high)
rather than numeric scores, and does not reproduce any proprietary country scores.

This plugin is independent and is not affiliated with, sponsored by, or endorsed by
Erin Meyer, Hofstede Insights, the GLOBE project, or Richard Lewis Communications.

Cultural tendencies describe groups, not individuals. Use them as a starting
hypothesis and adjust to the people in front of you.

MIT © Eric Wong (pswong661-eng)
