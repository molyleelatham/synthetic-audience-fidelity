# Synthetic Audience Fidelity Lab

[![ci](https://github.com/molyleelatham/synthetic-audience-fidelity/actions/workflows/ci.yml/badge.svg)](https://github.com/molyleelatham/synthetic-audience-fidelity/actions/workflows/ci.yml)
![python](https://img.shields.io/badge/python-3.11%2B-blue)

**Does a synthetic audience answer the way a real population would?** This repo measures it, and is small enough to read in an afternoon.

A synthetic audience is a panel of LLM personas that stands in for real people, so a brand can test a message before spending the media money (the product Artificial Societies sells). That claim is only as good as the measurement behind it. This lab:

1. **Builds a panel** whose demographics match a real population, and reports how well it fits.
2. **Scores the panel** against a real survey with subgroup breakdowns (GSS 2022): Jensen-Shannon divergence, Wasserstein distance, and *steerability*, meaning whether a demographic shifts synthetic answers the same way it shifts human ones.
3. **Writes a client report** from a one-page brief, with the fidelity number printed next to the "winner" as a caveat, not a footnote.

## TL;DR

Gemini 2.5 Flash Lite, 200 personas, 20 GSS items, **$0.12** total spend:

- **Persona prompts help.** The persona panel is much closer to real GSS answers than the model's own unconditioned answer (JS lift **+0.184**, 95% CI 0.104 to 0.271).
- **They don't help enough.** The panel is still **worse than a uniform random draw** on JS divergence (−0.098, CI −0.158 to −0.048).
- **Subgroup direction is partly right.** Steerability correlation **0.37** (CI 0.07 to 0.52): demographics move synthetic answers the right way more often than chance, but pairwise calls are noisy.
- **The failure mode is overconfidence.** Some items are near-perfect (gun permits: 69.7% human vs 68.0% panel). Others collapse to a spike (happiness: humans 23 / 55 / 22, panel 1.5 / 98.5 / 0).

A mock provider, never fit to GSS, is kept as a negative control. It loses to uniform, as it should.

## Contents

- [Quickstart](#quickstart)
- [Results](#results)
- [Ground truth](#ground-truth)
- [How it works](#how-it-works)
- [Design choices](#design-choices)
- [Running a real model](#running-a-real-model)
- [Repository layout](#repository-layout)
- [Limits and next steps](#limits-and-next-steps)

## Quickstart

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/). No API key needed.

```bash
git clone https://github.com/molyleelatham/synthetic-audience-fidelity
cd synthetic-audience-fidelity
uv sync --group dev

make ci       # ruff, mypy (strict), pytest
make demo     # offline mock benchmark + the worked insurance report
make report   # the insurance brief only
```

Open `reports/uk_contents_insurance/report.html` to see the client-facing output.

| Command | What it does |
| --- | --- |
| `fidelitylab prepare-gss` | Download GSS 2022, verify its SHA-256, write weighted aggregates |
| `fidelitylab simulate` | Sample a GSS-matched panel and ask it the benchmark |
| `fidelitylab evaluate` | Score persona, unconditioned, and uniform against GSS |
| `fidelitylab report <brief.yaml>` | Run a client brief and write Markdown + HTML |
| `fidelitylab demo` | Mock benchmark plus the worked example brief |

## Results

### Gemini 2.5 Flash Lite on 20 GSS items

`google/gemini-2.5-flash-lite` via OpenRouter, temperature 0, 200 personas, seed 7, 20 items, plus 200 unconditioned draws of the same items. 400 bootstrap replicates. Refusals: 0 of 4,000 persona answers. Artifacts: [`results/gemini25_flash_lite_gss2022/`](results/gemini25_flash_lite_gss2022/).

At temperature 0 the unconditioned baseline is one greedy letter, repeated: a point mass on every item. Persona prompts still differ, so the panel can spread out.

| | Mean JS (base 2) ↓ | 95% CI | Mean Wasserstein-1 ↓ | 95% CI |
| --- | ---: | ---: | ---: | ---: |
| Persona panel | 0.1712 | 0.123 – 0.230 | 0.413 | 0.329 – 0.522 |
| Unconditioned model | 0.3550 | 0.297 – 0.422 | 0.696 | 0.560 – 0.869 |
| Uniform | **0.0733** | 0.056 – 0.092 | **0.400** | 0.323 – 0.484 |

Lift = distance(baseline) − distance(persona). Positive means the persona panel is closer to weighted GSS.

| Comparison | Lift | 95% CI | Reading |
| --- | ---: | ---: | --- |
| JS vs unconditioned | **+0.184** | 0.104 to 0.271 | Personas beat the model's own greedy answer |
| Wasserstein vs unconditioned | **+0.283** | 0.125 to 0.455 | Same direction |
| JS vs uniform | **−0.098** | −0.158 to −0.048 | Still reliably worse than knowing nothing |
| Wasserstein vs uniform | **−0.013** | −0.145 to 0.097 | Not distinguishable from zero |

| Steerability | Value | 95% CI |
| --- | ---: | ---: |
| Correlation of subgroup means | **0.370** | 0.067 to 0.520 |
| Pairwise sign agreement | 0.400 | 0.238 to 0.525 |

**The shape of the errors matters more than the mean.**

| Item | Human (weighted GSS) | Persona panel |
| --- | --- | --- |
| Gun permits: favor | 69.7% | 68.0% ✅ |
| Life is dull | 4.6% | 0% (close on "exciting" / "routine") |
| Happiness: very / pretty / not too | 23.2 / 55.2 / 21.6 | 1.5 / 98.5 / 0 ❌ |
| Welfare spending | ~31 / 35 / 34 three-way split | point mass on "too much" ❌ |
| Working mother can have a warm relationship with child | spread across the scale | 98.5% strongly agree ❌ |

Conditioning helps, and it is not enough. The model has a sharp opinion. Personas pull it toward the public on some items, and in the right direction on average across subgroups, but leave several items as a spike in the wrong place. A uniform distribution has no spike, which is why it wins on Jensen-Shannon. (Raw Wasserstein mixes 2-point and 7-point items, so JS is the better cross-question summary.)

### The same model on a client brief

600 England-and-Wales adults, seed 11, temperature 0, three message lines for a fictional insurer, Harbour & Co. Report: [`reports/uk_contents_insurance_gemini/report.html`](reports/uk_contents_insurance_gemini/report.html).

| Message line | Positive response (fairly or very likely) |
| --- | ---: |
| "Someone picks up" | **98.2%** |
| "Price and speed" | 71.5% |
| "Belongings" | 47.7% |

"Someone picks up" leads "Price and speed" by **0.323** score points (95% CI 0.280 to 0.368), so the report calls it. Every age band and both sexes lean the same way. North East is not called (22 personas, below the n ≥ 30 rule).

Read that next to the GSS table. The winner is stable *inside this panel*, but the panel's opinions are too sharp, the benchmark population is US adults, and tenure is a household margin crossed independently of age. The report's fidelity section says this before the table. It is a directional read for a fictional brief, not a UK validation.

### Negative control: the mock still loses

The first pass had no API key, and it stays committed: a hash that was never fit to anyone should not beat a uniform draw, and it doesn't. 400 personas, seed 7, temperature 0.7, all 29 items:

| | Value |
| --- | ---: |
| Persona JS | 0.1495 |
| Unconditioned mock JS | 0.1536 |
| Uniform JS | 0.0695 |
| JS lift vs unconditioned | +0.004 (−0.016 to +0.024) |
| Steerability correlation | −0.070 (−0.186 to +0.060) |

On the same brief the mock's price-vs-belongings gap is 0.030 (−0.117 to +0.198), so that report says *no clear winner*. See [`results/mock_gss2022/`](results/mock_gss2022/) and [`reports/uk_contents_insurance/`](reports/uk_contents_insurance/).

## Ground truth

### The humans are real

Ground truth is the [GSS 2022](https://gss.norc.org/get-the-data/stata.html) single-year public-use file (`GSS2022.dta`, zip SHA-256 `ba0bc3255ce59d5351b8e5382c81d9d29ad6275d61cf24f6f027b69ef2e97fd0`).

- **4,149 respondents**: 3,544 from the 2010 full-probability frame and 605 from the AmeriSpeak oversample.
- **Weight `WTSSNRPS_AS`**, which NORC recommends for the combined file. The codebook's printed percentages are unweighted and baseline-only, so they won't match these figures one-for-one.
- **29 ordinal items**, with ballot-missingness left as ballot-missingness. `trust`, `helpful`, and `fair` are excluded: the 2022 codebook says those columns changed in the web interview and are mode-sensitive.

Example: general happiness, weighted, is **23.2% very happy, 55.2% pretty happy, 21.6% not too happy** (n = 4,122; Kish effective sample size 1,577). The codebook's unweighted baseline split is 22.1 / 55.2 / 22.7: same shape, different weight and sample.

The aggregate is committed at [`data/processed/gss2022_ground_truth.json`](data/processed/gss2022_ground_truth.json). The microdata is not.

### Matching marginals is not matching the population

Raking (iterative proportional fitting) from a uniform seed hits the GSS sex, age-band, degree, and region margins to a max absolute error of `1.1e-16`. But that joint is the *independence* joint:

- Against the weighted sex × age-band × census-region table (n = 3,884 complete cases), its total variation is **0.049**: about 5% of the probability mass would have to move to recover the real cross-tab.
- A 400-person panel drawn from the raked joint then misses the target margins by up to **3.4 percentage points** (degree) from sampling alone.

Both numbers are in `results/mock_gss2022/simulation_persona.json` under `panel_fit`.

Same diagnostic on Census 2021, England and Wales, adults 18+ (47,205,343 people in TS009; 24,783,199 households in TS054): uniform-seed raking matches every one-way margin and sits **0.0368** total variation from the published sex × age-band × region table. So the client panel is drawn from that published table directly, crossed with the national household tenure margin. It does not pretend tenure is independent of age: younger adults rent more than a household-tenure margin implies, and the report says so.

## How it works

```mermaid
flowchart LR
  subgraph targets [Population targets]
    GSS[GSS 2022 microdata]
    ONS[ONS Census 2021 TS009 and TS054]
  end
  GSS --> AGG[Weighted shares by subgroup]
  ONS --> PANEL[Panel sample]
  AGG --> RAKE[IPF raking and fit report]
  RAKE --> PANEL
  PANEL --> SIM[Async runner, cache, retries]
  MOCK[Mock provider] --> SIM
  LLM[OpenAI-compatible provider] --> SIM
  AGG --> EVAL[JS, Wasserstein, steerability, bootstrap]
  SIM --> EVAL
  UNIF[Uniform baseline] --> EVAL
  EVAL --> REP[Markdown and HTML brief]
  PANEL --> REP
```

**Panel.** GSS categories are sex, age band (18–34, 35–49, 50–64, 65+), degree, and census region. The UK brief uses sex, the same age bands, region, and tenure (owns outright, mortgage, shared ownership, social rented, private rented, rent free). IPF from a uniform seed returns the maximum-entropy joint (independence), and preserves odds ratios when the seed isn't uniform. The fit report gives both the IPF error and the total variation against a real cross-tab when one exists.

**Asking.** Each persona gets one sampled answer letter per question. The cache key hashes provider, model, prompt version, temperature, seed, persona, and question, so a rerun doesn't pay twice and a wording change misses the cache. Refusals are dropped and counted. The unconditioned baseline is the same provider with the profile omitted, not a "typical respondent" persona.

**Scoring.** Options are ordered as the respondent saw them, showcard interiors included.
- *Wasserstein-1* on ranks `0 … K-1`: the L1 gap between CDFs, in option-steps.
- *Jensen-Shannon*, base 2: two point masses on different options score 1.
- *Steerability*: Pearson correlation of subgroup mean ranks, plus the fraction of subgroup pairs whose gap has the same sign. Cells under 30 unweighted humans or 30 synthetic answers are dropped. Flat subgroup means give an *undefined* correlation, not a fake zero.
- *Uniform baseline* is the exact `1/K` distribution, not a finite sample, so the panel gets no sampling-error discount against it.

**Uncertainty.** Each bootstrap replicate resamples questions, resamples personas, and draws a multinomial of the unweighted human n from the weighted share. Intervals are percentile intervals. They ignore `vstrat` and `vpsu` and don't redo post-stratification, so they are **too narrow** as survey variance. For happiness, Kish effective n is ~1,580 against 4,122 answers; that's the size of what's being ignored.

## Design choices

- **GSS, not OpinionQA.** OpinionQA is closer to this product, but its release URL has broken often enough that its GitHub issues say so (2024, 2025, 2026), and the underlying Pew ATP file has its own terms. GSS downloaded, with a pinned hash.
- **`WTSSNRPS_AS`, not `WTSSNRPS`.** The latter drops the 605 AmeriSpeak cases. The codebook is explicit.
- **Don't rake the client panel from a uniform seed.** The census cross-tab exists. Raking still runs so the report can show what marginal-only fitting would have cost (TV 0.0368).
- **Tenure stays a household margin.** TS054 counts households. Crossing it with a person table, independent of age, is an assumption, and it's labelled as one. Council and housing-association landlords stay pooled as social rented, because ONS warns respondents confuse them.
- **One letter per persona, not token probabilities.** That's what a panel product ships. It's noisier than log-probabilities. The mock also returns its categorical probabilities, but the scored artifact uses the sample so the numbers are comparable to the chat path.
- **The mock is not tuned to GSS.** Otherwise the table would demo the fitting, not the metric. The hash is `mock-ordinal-hash-v1`; changing it changes the committed numbers, and `tests/test_committed_results.py` fails until they're updated on purpose.
- **A segment call needs evidence.** The bootstrap interval on the leader's margin must clear zero, and n ≥ 30. Otherwise the report says it doesn't know.

## Running a real model

Any OpenAI-compatible `/chat/completions` endpoint works.

```bash
export FIDELITY_API_KEY=...                   # or OPENAI_API_KEY
export FIDELITY_BASE_URL=https://api.openai.com/v1
export FIDELITY_MODEL=gpt-4o-mini             # optional

uv run fidelitylab simulate --provider openai --n 200 --temperature 0 --seed 7
uv run fidelitylab evaluate --n-boot 400
```

- `--questions natfare,fechld,...` restricts to a subset of the 29 items (the Gemini run used 20).
- `--concurrency` caps in-flight requests (default 8).
- `--dry-run` forces the mock even if a key is set.
- Temperature 0 is the right first paid run: one greedy letter, easier to interpret.

The committed Gemini run used `FIDELITY_BASE_URL=https://openrouter.ai/api/v1` and `FIDELITY_MODEL=google/gemini-2.5-flash-lite`. OpenRouter reported **$0.12** for 200 personas × 20 items, the unconditioned baseline, and the 600-persona brief together.

**Cost scales linearly in calls**: `N × Q` for the persona condition plus another `N × Q` for the unconditioned baseline (Q = 29 for the full benchmark). At 1,000 personas that's 58,000 short completions, dominated by provider latency at your concurrency. The SQLite cache makes reruns free. Price other models from the provider's current rate card.

**Rebuilding ground truth.** `make prepare` downloads `2022_stata.zip` (or takes `--zip`), checks the pinned SHA-256, refuses a different file, and writes the aggregate. The raw `.dta` lives in `data/raw/` and is gitignored.

## Repository layout

```
src/fidelitylab/
  sampling/    IPF raking, total variation, finite-panel draws
  data/        GSS aggregation, Census 2021 loader, item list
  providers/   Provider protocol, mock, OpenAI-compatible client
  simulate/    prompts (v1), SQLite cache, concurrency cap, backoff
  metrics/     distances, steerability, question-and-persona bootstrap
  report/      brief YAML, segment calls, HTML rendering
  cli.py       prepare-gss | simulate | evaluate | report | demo
data/          ONS census tables, processed GSS aggregate
examples/      client briefs (YAML)
results/       committed benchmark runs (Gemini, mock)
reports/       committed client reports (Markdown + HTML)
tests/         unit tests + checks that committed numbers reproduce
```

## Limits and next steps

**Known limits.**
- The benchmark is US adults in 2022; the brief is England and Wales. A GSS gap is a ceiling on trust for a UK audience, not a validation of one.
- The bootstrap is not design-based (see [Uncertainty](#how-it-works)).
- Several items are on a ballot, so human n is ~2,000 rather than ~4,000.
- 2022 mixed interviewer and web modes.
- Averaging raw Wasserstein across items of different length mixes units.

**Next, in order:**

1. **Calibrate the answers, not just the demographics.** Post-stratifying to census margins doesn't fix a wrong opinion. Fit a small map from synthetic to human shares on held-out GSS items, and show before/after in the fidelity report.
2. **Use token log-probabilities** where the server exposes them, keeping the one-letter sample as the production path.
3. **Design-based intervals**: bootstrap `vstrat` / `vpsu`, or at least scale by a design effect.
4. **Seed IPF with a cross-tab** when one exists; when it doesn't, report the total variation you couldn't measure.
5. **UK ground truth**: British Social Attitudes or the British Election Study, once download and licence are as checkable as this GSS file.
6. **Only then, a fine-tuned persona model.** Fine-tuning without the metric above is how a synthetic audience learns to sound plausible and stay wrong.

At 1,000 personas the interesting latency number isn't one call's mean. It's the wall time of `N × Q` at fixed concurrency with a cold cache, plus the retry fraction. That belongs in the same report as the fidelity table, because a client will ask what the panel cost before they ask what it means.

## License

MIT (as declared in `pyproject.toml`). Data sources keep their own terms: see [`data/ons/SOURCE.md`](data/ons/SOURCE.md) for ONS and the [GSS data page](https://gss.norc.org/get-the-data/stata.html) for NORC.
