# GSS 2022 fidelity

Provider `mock` / model `mock-ordinal-hash-v1`. Bootstrap 400 replicates, seed 0.

Lift is distance(baseline) − distance(persona). Positive means the persona panel is closer to the weighted GSS distribution.

| | Mean JS (base 2) | 95% interval | Mean Wasserstein-1 | 95% interval |
| --- | ---: | ---: | ---: | ---: |
| persona | 0.1495 | 0.1181 – 0.1920 | 0.5332 | 0.4395 – 0.6488 |
| default | 0.1536 | 0.1220 – 0.1922 | 0.5273 | 0.4423 – 0.6421 |
| uniform | 0.0695 | 0.0546 – 0.0838 | 0.3959 | 0.3246 – 0.4627 |

- JS lift vs default: 0.0041 (-0.0157 – 0.0242)
- JS lift vs uniform: -0.0800 (-0.1215 – -0.0490)
- Wasserstein lift vs default: -0.0059 (-0.0610 – 0.0477)
- Wasserstein lift vs uniform: -0.1373 (-0.2446 – -0.0382)

- Persona steerability: correlation -0.070 (-0.186 – 0.060); pairwise sign agreement 0.481 (0.419 – 0.530).
- Default model steerability: correlation undefined; pairwise sign agreement 0.000.
- Uniform steerability: correlation undefined; pairwise sign agreement 0.000.

Percentile intervals resample benchmark questions and personas, and draw a multinomial of the unweighted respondent count from the weighted human share. They are not GSS design-based intervals: vstrat and vpsu are ignored, so the intervals are too narrow as a statement of survey variance.

## Per question (persona panel)

| Question | Topic | JS | Wasserstein | Human n | Synthetic n | Refusals |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| satjob | wellbeing | 0.4154 | 1.6007 | 2953 | 400 | 0 |
| eqwlth | government | 0.3588 | 0.9322 | 2760 | 400 | 0 |
| helppoor | government | 0.3412 | 0.7766 | 2731 | 400 | 0 |
| conpress | confidence | 0.2757 | 0.8306 | 2749 | 400 | 0 |
| tax | government | 0.2753 | 0.6404 | 2680 | 400 | 0 |
| fefam | gender | 0.2322 | 1.0332 | 2735 | 400 | 0 |
| fechld | gender | 0.2294 | 0.5621 | 2752 | 400 | 0 |
| gunlaw | safety | 0.2111 | 0.5219 | 2711 | 400 | 0 |
| nateduc | spending | 0.1831 | 0.8159 | 2061 | 400 | 0 |
| cappun | safety | 0.1725 | 0.4657 | 3929 | 400 | 0 |
| life | wellbeing | 0.1451 | 0.5711 | 2738 | 400 | 0 |
| health | wellbeing | 0.1430 | 0.6536 | 4142 | 400 | 0 |
| confinan | confidence | 0.1287 | 0.4035 | 2760 | 400 | 0 |
| conmedic | confidence | 0.1242 | 0.5061 | 2763 | 400 | 0 |
| fear | safety | 0.1202 | 0.3966 | 2726 | 400 | 0 |
| coneduc | confidence | 0.1135 | 0.4696 | 2759 | 400 | 0 |
| confed | confidence | 0.1134 | 0.4793 | 2738 | 400 | 0 |
| natheal | spending | 0.1071 | 0.4558 | 2046 | 400 | 0 |
| natfare | spending | 0.0989 | 0.5002 | 2018 | 400 | 0 |
| helpnot | government | 0.0859 | 0.3329 | 2681 | 400 | 0 |
| happy | wellbeing | 0.0756 | 0.3040 | 4122 | 400 | 0 |
| natcity | spending | 0.0734 | 0.3837 | 1975 | 400 | 0 |
| satfin | wellbeing | 0.0718 | 0.4651 | 4127 | 400 | 0 |
| contv | confidence | 0.0642 | 0.2748 | 2743 | 400 | 0 |
| conbus | confidence | 0.0598 | 0.3163 | 2727 | 400 | 0 |
| fehire | gender | 0.0576 | 0.3658 | 2744 | 400 | 0 |
| natenvir | spending | 0.0244 | 0.0916 | 2052 | 400 | 0 |
| natcrime | spending | 0.0217 | 0.1821 | 2037 | 400 | 0 |
| conlegis | confidence | 0.0137 | 0.1299 | 2740 | 400 | 0 |
