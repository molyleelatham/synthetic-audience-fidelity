# Synthetic Audience Fidelity Lab

Artificial Societies sells a synthetic audience: a panel of personas that is supposed to answer the way a real population would, so a brand can test a message before spending the media money. The claim is only as good as the measurement behind it. This repo is that measurement, built small enough to read.

It does three things.

1. Draw a persona panel whose demographics match a real population, and report the fit.
2. Score the panel on a public survey with real subgroup breakdowns: Wasserstein distance, Jensen-Shannon divergence, and whether a demographic moves the synthetic answers in the same direction it moves human answers.
3. Turn a one-page client brief into a segment report that shows the fidelity number next to the "winner", as a caveat rather than a footnote.

One real model has been run, through OpenRouter, on a cheap model. The human distributions were already real. The mock run is still in the repo as a negative control: a hash that was never fit to GSS, and that loses to a uniform draw.

## Result

### Gemini 2.5 Flash Lite on 20 GSS items

`google/gemini-2.5-flash-lite`, temperature 0, 200 personas, seed 7, 20 items, plus 200 unconditioned draws of the same items. 400 bootstrap replicates. OpenRouter spend for this run and the brief below was **$0.12**. Artifacts: `results/gemini25_flash_lite_gss2022/`.

Temperature 0 means the unconditioned baseline is one greedy letter, repeated. It is a point mass on every item. Persona prompts still differ, so the panel can spread out. Refusals: 0 of 4,000 persona answers.

| | Mean JS (base 2) | 95% interval | Mean Wasserstein-1 | 95% interval |
| --- | ---: | ---: | ---: | ---: |
| Persona panel | 0.1712 | 0.123 – 0.230 | 0.413 | 0.329 – 0.522 |
| Unconditioned model | 0.3550 | 0.297 – 0.422 | 0.696 | 0.560 – 0.869 |
| Uniform | 0.0733 | 0.056 – 0.092 | 0.400 | 0.323 – 0.484 |

Lift is distance(baseline) − distance(persona). Positive means the persona panel is closer to weighted GSS.

- JS lift vs the unconditioned model: **+0.184** (0.104 to 0.271). Persona text beats the model's own greedy answer.
- Wasserstein lift vs the unconditioned model: **+0.283** (0.125 to 0.455). Same direction.
- JS lift vs uniform: **−0.098** (−0.158 to −0.048). The panel is still reliably worse than knowing nothing.
- Wasserstein lift vs uniform: **−0.013** (−0.145 to 0.097). On option-steps, the gap versus uniform is not distinguishable from zero.
- Steerability correlation: **0.370** (0.067 to 0.520). The interval is above zero, so subgroup means move with the human means more than chance. Sign agreement is only **0.400** (0.238 to 0.525): the correlation is real and the pairwise calls are noisy.

The shape of the errors matters more than the mean. Gun permits are close: humans **69.7% favor**, the panel **68.0%**. "Is life exciting, routine, or dull?" is close on the first two options and never says dull (human 4.6%, panel 0). Happiness collapses: humans are **23.2 / 55.2 / 21.6**, the panel is **1.5 / 98.5 / 0**. Welfare spending is a point mass on "too much" against a human three-way split of about **31 / 35 / 34**. A working mother can raise a warm child: humans spread across the agree scale, the panel is **98.5% strongly agree**.

So conditioning helps, and it is not enough. The model has a sharp opinion. Personas pull that opinion toward the public on some items and in the right direction on average across subgroups, and they leave several items as a spike in the wrong place. A uniform distribution has no spike, which is why it wins on Jensen-Shannon. Raw Wasserstein mixes 2-point and 7-point items; JS is the cross-question summary.

### The same model on the insurance brief

600 England-and-Wales adults, seed 11, temperature 0, three fictional Harbour & Co. contents lines. Report: `reports/uk_contents_insurance_gemini/report.html`.

"Someone picks up" leads "Price and speed" by **0.323** score points, 95% interval **0.280 to 0.368**. The report calls it. Positive response (fairly or very likely) is **98.2%** for that line, **71.5%** for the price line, **47.7%** for the belongings line. Every age band and both sexes lean the same way. North East is not called: 22 personas.

Read that next to the GSS table. The winner is stable inside this panel. The panel's opinions are too sharp, the benchmark population is US adults, and tenure is a household margin crossed on independently of age. The fidelity section of the report says this before the table. It is a directional read for a fictional brief, not a UK validation.

### The mock still loses, and that file stays

The first pass had no key. It is still committed, because a hash that is not fit to anyone should not beat a uniform draw, and it does not. 400 personas, seed 7, temperature 0.7, all 29 items: persona JS **0.1495**, unconditioned mock **0.1536**, uniform **0.0695**. JS lift vs the unconditioned mock **+0.004** (−0.016 to +0.024). Steerability correlation **−0.070** (−0.186 to +0.060). On the same brief the mock's gap between price and belongings is **0.030** (−0.117 to +0.198), so that report says no clear winner. `results/mock_gss2022/`, `reports/uk_contents_insurance/`.

## Ground truth

### The humans are real

Ground truth is the [GSS 2022](https://gss.norc.org/get-the-data/stata.html) single-year public-use file (`GSS2022.dta`, zip SHA-256 `ba0bc3255ce59d5351b8e5382c81d9d29ad6275d61cf24f6f027b69ef2e97fd0`). 4,149 respondents: 3,544 from the 2010 full-probability frame and 605 from the AmeriSpeak oversample. The weight is `WTSSNRPS_AS`, which NORC recommends for that combined file. The codebook's printed percentages are unweighted and baseline-only, so they will not match these figures one-for-one.

Twenty-nine ordinal items, ballot-missingness left as ballot-missingness. `trust`, `helpful`, and `fair` are excluded: the 2022 codebook says the legacy columns were replaced in the web interview and are mode-sensitive, so they are not the cross-section.

On general happiness, weighted shares are **23.2% very happy, 55.2% pretty happy, 21.6% not too happy** (n = 4,122; Kish effective sample size 1,577). The codebook's unweighted baseline split is 22.1 / 55.2 / 22.7. Same shape, different weight and sample. The aggregate is `data/processed/gss2022_ground_truth.json`. The microdata is not in the repo.

### Matching marginals is not matching the population

Raking (iterative proportional fitting) from a uniform seed hits the GSS sex, age-band, degree, and region margins to a max absolute error of `1.1e-16`. That joint is the independence joint. Against the weighted sex × age-band × census-region table (n = 3,884 complete cases) its total variation is **0.049**. About five percent of the probability mass would have to move to recover the real cross-tab. A panel of 400 drawn from the raked joint then misses the target margins by up to **3.4 percentage points** (degree) from sampling alone. Both numbers are in `results/mock_gss2022/simulation_persona.json` under `panel_fit`.

The same diagnostic on Census 2021 for England and Wales, adults 18+ (47,205,343 people in TS009; 24,783,199 households in TS054): uniform-seed raking matches the one-way margins, and sits **0.0368** total variation away from the published sex × age-band × region table. The client panel is drawn from that published table, crossed with the national household tenure margin. It does not pretend tenure is independent of age just because the fit on each margin is perfect. Younger adults rent more than a household-tenure margin says. The report says so.

The uniform baseline is the exact `1/K` distribution, not a finite sample, so a panel is not given a sampling-error discount against it. Raw Wasserstein is in option-steps and is not on one scale across items of different length. Per-question tables are in the two `evaluation.md` files.

## Architecture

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

| Module | Job |
| --- | --- |
| `sampling` | IPF, total variation, finite-panel draws |
| `data` | GSS aggregate, Census 2021 loader, item list |
| `providers` | `Provider` protocol, mock, chat-completions client |
| `simulate` | Prompt v1, SQLite cache, concurrency cap, backoff |
| `metrics` | Distances, steerability, question-and-persona bootstrap |
| `report` | Brief YAML, segment calls, HTML |
| `cli` | `prepare-gss`, `simulate`, `evaluate`, `report`, `demo` |

## Method

**Panel.** Categories are sex, age band (18–34, 35–49, 50–64, 65+), degree, and census region for GSS. The UK brief uses sex, the same age bands from single year of age, region, and tenure (owns outright, mortgage, shared ownership, social rented, private rented, rent free). IPF from a uniform seed returns the maximum-entropy joint, which is independence, and it preserves odds ratios if the seed is not uniform. The fit report gives both the IPF error and the total variation against a real cross-tab when one exists.

**Asking.** Each persona gets one sampled letter. The cache key is the hash of provider, model, prompt version, temperature, seed, persona, and question, so a rerun does not pay twice and a wording change misses. Refusals are dropped and counted. There were none in the mock run. The unconditioned baseline is the same provider with the profile omitted, not a "typical respondent" persona. The OpenAI-compatible client speaks `/chat/completions` only. Set `FIDELITY_BASE_URL` for another host. Token log-probabilities are the better estimator and are not required, because compatible servers disagree on that extension.

**Scoring.** Options are ordered as the respondent saw them, showcard interiors included. Wasserstein-1 on ranks `0 … K-1` is the L1 gap between CDFs. Jensen-Shannon is base 2, so two point masses on different options score 1. Steerability is the Pearson correlation of subgroup mean ranks, plus the fraction of pairs whose gap has the same sign. Cells under 30 unweighted humans and 30 synthetic answers are left out. A method with flat subgroup means gets an undefined correlation rather than a fake zero.

**Uncertainty.** A replicate resamples the 29 questions, resamples personas, and draws a multinomial of the unweighted human n from the weighted share. The interval is a percentile interval. It ignores `vstrat` and `vpsu`, and it does not redo the post-stratification, so it is too narrow as a survey variance. Happiness has a Kish effective n of about 1,580 against 4,122 answers; that is the size of the thing being ignored.

## Design choices

- **GSS, not OpinionQA.** OpinionQA is the closer cousin of this product, and its release URL has been broken often enough that the GitHub issues say so (2024, 2025, and again in 2026). The underlying Pew American Trends Panel file also has its own terms, separate from Pew's general content licence. GSS is the file that actually downloaded, with a pinned hash.
- **Weight the combined 2022 file with `WTSSNRPS_AS`.** Using `WTSSNRPS` would drop the 605 AmeriSpeak cases on the floor. The codebook is explicit.
- **Do not rake the client panel from a uniform seed.** The census cross-tab exists. Raking is still run, so the report can show what marginal-only fitting would have cost (TV 0.0368).
- **Tenure stays a household margin.** TS054 is households. Crossing it, independent of age, with a person table is an assumption, and it is labeled as one. ONS also warns that council and housing-association landlords get confused; they stay pooled as social rented.
- **One letter per persona, not a distribution over tokens.** That is what a panel product ships. It is noisier than log-probabilities. The mock also returns its categorical probabilities; the scored artifact uses the sample, so the number is comparable to the chat path.
- **The mock is not tuned to GSS.** If it had been, the table above would be a demo of the fitting, not of the metric. The hash is `mock-ordinal-hash-v1`. Changing it should change the committed numbers, and `tests/test_committed_results.py` will fail until those numbers are updated on purpose.
- **A segment call requires the bootstrap interval on the full-sample leader's margin to clear zero, and n ≥ 30.** Otherwise the report says it does not know.

## Run it

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --group dev
make ci          # ruff, mypy, pytest
make demo        # offline mock benchmark and the Harbour report
make report      # brief only
```

`make prepare` rebuilds the GSS aggregate. It downloads `2022_stata.zip` unless you pass `--zip`, checks the pinned SHA-256, and refuses a different file. The raw `.dta` stays in `data/raw/` and is gitignored.

A real model, when a key exists:

```bash
export FIDELITY_API_KEY=...          # or OPENAI_API_KEY
export FIDELITY_MODEL=gpt-4o-mini    # optional
export FIDELITY_BASE_URL=https://api.openai.com/v1
uv run fidelitylab simulate --provider openai --n 200 --temperature 0 --seed 7
uv run fidelitylab evaluate --n-boot 400
```

`--dry-run` forces the mock even if a key is set. Temperature 0 is the right first paid run: one greedy letter, easier to interpret. The run above used OpenRouter (`FIDELITY_BASE_URL=https://openrouter.ai/api/v1`, model `google/gemini-2.5-flash-lite`): 200 personas × 20 items, the unconditioned baseline, and the 600-persona brief. The key is an environment variable. It is not in the repo. OpenRouter reported **$0.12** of usage for the day of that run.

Cost is linear in calls. The persona condition is `N × 29` completions and the unconditioned baseline is another `N × 29`. Prompts are short (a profile, a question, a letter). At 1,000 personas that is 58,000 calls, dominated by provider latency at `--concurrency`. The SQLite cache makes the rerun free. Price it from the provider's current card; this README will not invent a dollar figure.

## Limits, and what I would do next

The benchmark population is US adults in 2022. The brief is England and Wales. A GSS gap is a ceiling on trust for a UK insurance audience, not a validation of it. British Social Attitudes and the British Election Study are the right next ground truth, once the download and the licence are as checkable as this GSS file was.

Within GSS, the bootstrap is not design-based, several items are on a ballot so the human n is ~2,000 rather than ~4,000, and 2022 mixed interviewer and web modes. Averaging raw Wasserstein across items with different length mixes units.

Next, in order:

1. Calibrate the *answers*, not just the demographics. Post-stratifying a panel to census margins does not move a wrong opinion. A held-out set of GSS items can fit a small map from synthetic shares to human shares, and the fidelity report should show before and after.
2. Ask for token log-probabilities where the server has them, and keep the one-letter sample as the production path.
3. Bootstrap `vstrat` / `vpsu`, or at least scale intervals by a design effect. Happiness is closer to an effective n of 1,600 than 4,100.
4. When a cross-tab exists, seed IPF with it. When it does not, say the total variation you could not measure.
5. A UK opinion file under a licence that allows this kind of reuse.
6. Only then a fine-tuned persona model. Fine-tuning without the metric above is how a synthetic audience learns to sound plausible and stay wrong.

At 1,000 personas the interesting latency number is not the mean of one call. It is the wall time of `N × questions` at a fixed concurrency, with the cache cold, plus the fraction of calls that retry. That belongs in the same report as the fidelity table, because a client will ask what the panel cost before they ask what it means.
