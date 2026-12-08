# Harbour & Co. — UK contents insurance, worked example

Worked example, not a client engagement. Harbour & Co. is fictional. Unless the provider line names a real model, the scores are the mock respondent and are not a measurement of UK demand.


Provider `mock` / model `mock-ordinal-hash-v1`. Panel seed 11, n=600. Audience: England and Wales adults (Census 2021).

## How much to trust this

The numbers below are from the mock provider on the GSS 2022 benchmark. They check that the pipeline runs. They are not an estimate of how close a language model is to real respondents, and they are not a UK result.

- Persona mean JS 0.1495 (0.1181 – 0.1920); mean Wasserstein-1 0.5332 (0.4395 – 0.6488).
- JS lift vs unconditioned model: 0.0041 (-0.0157 – 0.0242). Positive means the persona panel is closer to GSS than the unconditioned model.
- JS lift vs uniform: -0.0800 (-0.1215 – -0.0490).

## Audience fit

Personas are drawn from the census sex × age-band × region joint, crossed with the national household tenure margin.

- Census adults 18+ in the sex × age × region table: 47,205,343. Households in the tenure table: 24,783,199.
- Total variation between the published sex × age × region joint and the independence joint (what uniform-seed raking would have produced): 0.0368.
- Uniform-seed IPF max absolute marginal error: 5.55e-17 (converged: True).
- This finite panel's max absolute marginal error: 0.041 (sex 0.020, age_band 0.009, region 0.015, tenure 0.041).
- Tenure is the Census 2021 household distribution (TS054), not a count of adults. It is applied independently of age, sex, and region. Age × sex × region is the published person cross-tab (TS009) for usual residents aged 18 and over. 'East' is the East of England region.
- Census tables: ONS TS009 and TS054 via Nomis, under the Open Government Licence v3.0.

## Overall

No clear winner (Price and speed leads, interval includes 0). Answered 600 of 600. Gap Price and speed minus The actual things: 0.030 (-0.117 – 0.198).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.400 | 55.8% |
| Someone picks up | 1.835 | 28.0% |
| The actual things | 2.370 | 54.0% |

## Segments

### age_band: 18-34

Leans The actual things. Answered 168 of 168. Gap The actual things minus Someone picks up: 0.315 (0.077 – 0.512).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.006 | 48.2% |
| Someone picks up | 2.048 | 38.7% |
| The actual things | 2.363 | 55.4% |

### age_band: 35-49

No clear winner (The actual things leads, interval includes 0). Answered 141 of 141. Gap The actual things minus Price and speed: 0.057 (-0.305 – 0.369).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.291 | 52.5% |
| Someone picks up | 1.752 | 22.7% |
| The actual things | 2.348 | 49.6% |

### age_band: 50-64

Leans Price and speed. Answered 149 of 149. Gap Price and speed minus The actual things: 0.295 (0.033 – 0.591).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.671 | 61.1% |
| Someone picks up | 1.685 | 26.2% |
| The actual things | 2.376 | 54.4% |

### age_band: 65+

No clear winner (Price and speed leads, interval includes 0). Answered 142 of 142. Gap Price and speed minus The actual things: 0.296 (-0.049 – 0.613).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.690 | 62.7% |
| Someone picks up | 1.824 | 22.5% |
| The actual things | 2.394 | 56.3% |

### sex: female

Leans The actual things. Answered 322 of 322. Gap The actual things minus Price and speed: 0.220 (0.019 – 0.422).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.196 | 50.0% |
| Someone picks up | 1.811 | 31.7% |
| The actual things | 2.416 | 55.9% |

### sex: male

Leans Price and speed. Answered 278 of 278. Gap Price and speed minus The actual things: 0.320 (0.115 – 0.554).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.637 | 62.6% |
| Someone picks up | 1.863 | 23.7% |
| The actual things | 2.317 | 51.8% |

### region: North East

Too few answers to call (n=22). Answered 22 of 22.

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.455 | 54.5% |
| Someone picks up | 1.818 | 18.2% |
| The actual things | 2.273 | 50.0% |

### region: North West

No clear winner (Price and speed leads, interval includes 0). Answered 80 of 80. Gap Price and speed minus The actual things: 0.013 (-0.501 – 0.463).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.325 | 56.2% |
| Someone picks up | 1.925 | 30.0% |
| The actual things | 2.312 | 45.0% |

### region: Yorkshire and The Humber

No clear winner (The actual things leads, interval includes 0). Answered 64 of 64. Gap The actual things minus Price and speed: 0.375 (-0.078 – 0.829).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.297 | 54.7% |
| Someone picks up | 1.672 | 21.9% |
| The actual things | 2.672 | 67.2% |

### region: East Midlands

No clear winner (The actual things leads, interval includes 0). Answered 48 of 48. Gap The actual things minus Price and speed: 0.000 (-0.543 – 0.625).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.562 | 62.5% |
| Someone picks up | 1.812 | 25.0% |
| The actual things | 2.562 | 66.7% |

### region: West Midlands

No clear winner (The actual things leads, interval includes 0). Answered 57 of 57. Gap The actual things minus Price and speed: 0.333 (-0.123 – 0.825).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 1.947 | 43.9% |
| Someone picks up | 1.912 | 22.8% |
| The actual things | 2.281 | 52.6% |

### region: East

No clear winner (Price and speed leads, interval includes 0). Answered 61 of 61. Gap Price and speed minus The actual things: 0.115 (-0.377 – 0.557).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.705 | 63.9% |
| Someone picks up | 1.803 | 32.8% |
| The actual things | 2.590 | 68.9% |

### region: London

Leans Price and speed. Answered 81 of 81. Gap Price and speed minus The actual things: 0.556 (0.185 – 0.914).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.741 | 65.4% |
| Someone picks up | 2.025 | 35.8% |
| The actual things | 2.185 | 44.4% |

### region: South East

No clear winner (The actual things leads, interval includes 0). Answered 94 of 94. Gap The actual things minus Price and speed: 0.245 (-0.138 – 0.649).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.117 | 44.7% |
| Someone picks up | 1.872 | 27.7% |
| The actual things | 2.362 | 56.4% |

### region: South West

No clear winner (Price and speed leads, interval includes 0). Answered 60 of 60. Gap Price and speed minus The actual things: 0.467 (-0.017 – 0.950).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.583 | 60.0% |
| Someone picks up | 1.700 | 28.3% |
| The actual things | 2.117 | 41.7% |

### region: Wales

No clear winner (The actual things leads, interval includes 0). Answered 33 of 33. Gap The actual things minus Price and speed: 0.030 (-0.606 – 0.758).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.364 | 54.5% |
| Someone picks up | 1.576 | 27.3% |
| The actual things | 2.394 | 48.5% |

### tenure: Owns outright

No clear winner (Price and speed leads, interval includes 0). Answered 195 of 195. Gap Price and speed minus The actual things: 0.292 (-0.005 – 0.579).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.651 | 63.6% |
| Someone picks up | 1.841 | 29.7% |
| The actual things | 2.359 | 54.9% |

### tenure: Owns with a mortgage or loan

No clear winner (Price and speed leads, interval includes 0). Answered 197 of 197. Gap Price and speed minus The actual things: 0.036 (-0.214 – 0.310).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.442 | 54.8% |
| Someone picks up | 1.701 | 22.8% |
| The actual things | 2.406 | 57.9% |

### tenure: Shared ownership

Too few answers to call (n=7). Answered 7 of 7.

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.143 | 42.9% |
| Someone picks up | 1.714 | 14.3% |
| The actual things | 2.286 | 57.1% |

### tenure: Social rented

Leans The actual things. Answered 93 of 93. Gap The actual things minus Someone picks up: 0.258 (0.021 – 0.495).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 1.935 | 45.2% |
| Someone picks up | 1.968 | 30.1% |
| The actual things | 2.226 | 39.8% |

### tenure: Private rented

No clear winner (The actual things leads, interval includes 0). Answered 108 of 108. Gap The actual things minus Price and speed: 0.167 (-0.297 – 0.565).

| Message | Mean score | Share at or above the positive cut |
| --- | ---: | ---: |
| Price and speed | 2.287 | 53.7% |
| Someone picks up | 1.963 | 33.3% |
| The actual things | 2.454 | 57.4% |

A call is 'no clear winner' when the 95% persona-bootstrap interval on the full-sample leader's margin over second place includes zero. Cells under 30 answered personas are not called.
