# Harbour & Co. — UK contents insurance, worked example

Worked example, not a client engagement. Harbour & Co. is fictional. Read the provider line before the scores. A mock provider is a pipeline check, not demand. A language-model panel is still not a UK validation: the fidelity section is the limit on how far to trust the winner.


Provider `openai-compatible` / model `google/gemini-2.5-flash-lite`. Panel seed 11, n=600. Audience: England and Wales adults (Census 2021).

## How much to trust this

Fidelity is from `google/gemini-2.5-flash-lite` on the GSS 2022 benchmark (US adults, post-stratified weight WTSSNRPS_AS). The client audience is England and Wales. A US gap does not transfer to this brief; use it as a ceiling on trust, not as a UK validation.

- Persona mean JS 0.1712 (0.1232 – 0.2299); mean Wasserstein-1 0.4129 (0.3286 – 0.5224).
- JS lift vs unconditioned model: 0.1838 (0.1043 – 0.2706). Positive means the persona panel is closer to GSS than the unconditioned model.
- JS lift vs uniform: -0.0979 (-0.1579 – -0.0483).

## Audience fit

Personas are drawn from the census sex × age-band × region joint, crossed with the national household tenure margin.

- Census adults 18+ in the sex × age × region table: 47,205,343. Households in the tenure table: 24,783,199.
- Total variation between the published sex × age × region joint and the independence joint (what uniform-seed raking would have produced): 0.0368.
- Uniform-seed IPF max absolute marginal error: 5.55e-17 (converged: True).
- This finite panel's max absolute marginal error: 0.041 (sex 0.020, age_band 0.009, region 0.015, tenure 0.041).
- Tenure is the Census 2021 household distribution (TS054), not a count of adults. It is applied independently of age, sex, and region. Age × sex × region is the published person cross-tab (TS009) for usual residents aged 18 and over. 'East' is the East of England region.
- Census tables: ONS TS009 and TS054 via Nomis, under the Open Government Licence v3.0.

## Overall

Leans Someone picks up. Answered 600 of 600. Gap Someone picks up minus Price and speed: 0.323 (0.280 – 0.368).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.672 | 71.5% |
| Someone picks up | 2.995 | 98.2% |
| The actual things | 1.793 | 47.7% |

## Segments

### age_band: 18-34

Leans Someone picks up. Answered 168 of 168. Gap Someone picks up minus Price and speed: 0.119 (0.060 – 0.185).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.982 | 89.9% |
| Someone picks up | 3.101 | 100.0% |
| The actual things | 2.339 | 75.0% |

### age_band: 35-49

Leans Someone picks up. Answered 141 of 141. Gap Someone picks up minus Price and speed: 0.241 (0.170 – 0.312).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.773 | 77.3% |
| Someone picks up | 3.014 | 100.0% |
| The actual things | 2.177 | 61.0% |

### age_band: 50-64

Leans Someone picks up. Answered 149 of 149. Gap Someone picks up minus Price and speed: 0.409 (0.315 – 0.497).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.591 | 62.4% |
| Someone picks up | 3.000 | 100.0% |
| The actual things | 1.564 | 32.2% |

### age_band: 65+

Leans Someone picks up. Answered 142 of 142. Gap Someone picks up minus Price and speed: 0.556 (0.430 – 0.683).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.289 | 53.5% |
| Someone picks up | 2.845 | 92.3% |
| The actual things | 1.007 | 18.3% |

### sex: female

Leans Someone picks up. Answered 322 of 322. Gap Someone picks up minus Price and speed: 0.155 (0.109 – 0.199).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.882 | 86.0% |
| Someone picks up | 3.037 | 100.0% |
| The actual things | 2.264 | 69.6% |

### sex: male

Leans Someone picks up. Answered 278 of 278. Gap Someone picks up minus Price and speed: 0.518 (0.442 – 0.601).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.428 | 54.7% |
| Someone picks up | 2.946 | 96.0% |
| The actual things | 1.248 | 22.3% |

### region: North East

Too few answers to call (n=22). Answered 22 of 22.

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.727 | 77.3% |
| Someone picks up | 3.000 | 100.0% |
| The actual things | 1.727 | 45.5% |

### region: North West

Leans Someone picks up. Answered 80 of 80. Gap Someone picks up minus Price and speed: 0.350 (0.237 – 0.500).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.525 | 60.0% |
| Someone picks up | 2.875 | 93.8% |
| The actual things | 1.525 | 38.8% |

### region: Yorkshire and The Humber

Leans Someone picks up. Answered 64 of 64. Gap Someone picks up minus Price and speed: 0.188 (0.093 – 0.297).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.812 | 82.8% |
| Someone picks up | 3.000 | 100.0% |
| The actual things | 2.031 | 60.9% |

### region: East Midlands

Leans Someone picks up. Answered 48 of 48. Gap Someone picks up minus Price and speed: 0.312 (0.146 – 0.479).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.771 | 77.1% |
| Someone picks up | 3.083 | 100.0% |
| The actual things | 1.750 | 43.8% |

### region: West Midlands

Leans Someone picks up. Answered 57 of 57. Gap Someone picks up minus Price and speed: 0.526 (0.333 – 0.737).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.474 | 63.2% |
| Someone picks up | 3.000 | 100.0% |
| The actual things | 1.421 | 36.8% |

### region: East

Leans Someone picks up. Answered 61 of 61. Gap Someone picks up minus Price and speed: 0.230 (0.115 – 0.361).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.770 | 78.7% |
| Someone picks up | 3.000 | 100.0% |
| The actual things | 1.885 | 55.7% |

### region: London

Leans Someone picks up. Answered 81 of 81. Gap Someone picks up minus Price and speed: 0.370 (0.259 – 0.506).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.778 | 69.1% |
| Someone picks up | 3.148 | 100.0% |
| The actual things | 1.988 | 55.6% |

### region: South East

Leans Someone picks up. Answered 94 of 94. Gap Someone picks up minus Price and speed: 0.287 (0.181 – 0.394).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.617 | 72.3% |
| Someone picks up | 2.904 | 93.6% |
| The actual things | 1.734 | 40.4% |

### region: South West

Leans Someone picks up. Answered 60 of 60. Gap Someone picks up minus Price and speed: 0.317 (0.167 – 0.467).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.683 | 70.0% |
| Someone picks up | 3.000 | 100.0% |
| The actual things | 2.217 | 61.7% |

### region: Wales

Leans Someone picks up. Answered 33 of 33. Gap Someone picks up minus Price and speed: 0.394 (0.182 – 0.636).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.606 | 72.7% |
| Someone picks up | 3.000 | 100.0% |
| The actual things | 1.485 | 30.3% |

### tenure: Owns outright

Leans Someone picks up. Answered 195 of 195. Gap Someone picks up minus Price and speed: 0.313 (0.241 – 0.390).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.738 | 70.3% |
| Someone picks up | 3.051 | 100.0% |
| The actual things | 1.692 | 44.1% |

### tenure: Owns with a mortgage or loan

Leans Someone picks up. Answered 197 of 197. Gap Someone picks up minus Price and speed: 0.274 (0.193 – 0.350).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.685 | 76.6% |
| Someone picks up | 2.959 | 98.0% |
| The actual things | 2.157 | 61.9% |

### tenure: Shared ownership

Too few answers to call (n=7). Answered 7 of 7.

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.286 | 57.1% |
| Someone picks up | 3.000 | 100.0% |
| The actual things | 1.857 | 42.9% |

### tenure: Social rented

Leans Someone picks up. Answered 93 of 93. Gap Someone picks up minus Price and speed: 0.602 (0.484 – 0.720).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.430 | 51.6% |
| Someone picks up | 3.032 | 98.9% |
| The actual things | 1.355 | 29.0% |

### tenure: Private rented

Leans Someone picks up. Answered 108 of 108. Gap Someone picks up minus Price and speed: 0.167 (0.065 – 0.269).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.759 | 82.4% |
| Someone picks up | 2.926 | 94.4% |
| The actual things | 1.685 | 44.4% |

A call is 'no clear winner' when the 95% persona-bootstrap interval on the full-sample leader's margin over second place includes zero. Cells under 30 answered personas are not called.
