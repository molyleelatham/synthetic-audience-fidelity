# GSS 2022 fidelity

Provider `openai-compatible` / model `google/gemini-2.5-flash-lite`. Bootstrap 400 replicates, seed 0.

Lift is distance(baseline) − distance(persona). Positive means the persona panel is closer to the weighted GSS distribution.

| | Mean JS (base 2) | 95% interval | Mean Wasserstein-1 | 95% interval |
| --- | ---: | ---: | ---: | ---: |
| persona | 0.1712 | 0.1232 – 0.2299 | 0.4129 | 0.3286 – 0.5224 |
| default | 0.3550 | 0.2972 – 0.4223 | 0.6956 | 0.5595 – 0.8691 |
| uniform | 0.0733 | 0.0557 – 0.0917 | 0.3996 | 0.3228 – 0.4835 |

- JS lift vs default: 0.1838 (0.1043 – 0.2706)
- JS lift vs uniform: -0.0979 (-0.1579 – -0.0483)
- Wasserstein lift vs default: 0.2827 (0.1251 – 0.4547)
- Wasserstein lift vs uniform: -0.0133 (-0.1450 – 0.0966)

- Persona steerability: correlation 0.370 (0.067 – 0.520); pairwise sign agreement 0.400 (0.237 – 0.525).
- Default model steerability: correlation undefined; pairwise sign agreement 0.000.
- Uniform steerability: correlation undefined; pairwise sign agreement 0.000.

Percentile intervals resample benchmark questions and personas, and draw a multinomial of the unweighted respondent count from the weighted human share. They are not GSS design-based intervals: vstrat and vpsu are ignored, so the intervals are too narrow as a statement of survey variance.

## Per question (persona panel)

| Question | Topic | JS | Wasserstein | Human n | Synthetic n | Refusals |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| natfare | spending | 0.4522 | 0.9698 | 2018 | 200 | 0 |
| fechld | gender | 0.4221 | 0.9229 | 2752 | 200 | 0 |
| conlegis | confidence | 0.2896 | 0.5249 | 2740 | 200 | 0 |
| happy | wellbeing | 0.2355 | 0.4333 | 4122 | 200 | 0 |
| helppoor | government | 0.2247 | 0.6381 | 2731 | 200 | 0 |
| conpress | confidence | 0.2240 | 0.5094 | 2749 | 200 | 0 |
| tax | government | 0.1986 | 0.3596 | 2680 | 200 | 0 |
| natheal | spending | 0.1804 | 0.3917 | 2046 | 200 | 0 |
| natenvir | spending | 0.1762 | 0.4388 | 2052 | 200 | 0 |
| natcrime | spending | 0.1563 | 0.3521 | 2037 | 200 | 0 |
| nateduc | spending | 0.1448 | 0.3266 | 2061 | 200 | 0 |
| fefam | gender | 0.1383 | 0.4211 | 2735 | 200 | 0 |
| conmedic | confidence | 0.1370 | 0.5111 | 2763 | 200 | 0 |
| satfin | wellbeing | 0.1104 | 0.3683 | 4127 | 200 | 0 |
| confinan | confidence | 0.1104 | 0.2540 | 2760 | 200 | 0 |
| eqwlth | government | 0.1040 | 0.2782 | 2760 | 200 | 0 |
| health | wellbeing | 0.0602 | 0.2833 | 4142 | 200 | 0 |
| cappun | safety | 0.0345 | 0.1943 | 3929 | 200 | 0 |
| life | wellbeing | 0.0244 | 0.0631 | 2738 | 200 | 0 |
| gunlaw | safety | 0.0002 | 0.0169 | 2711 | 200 | 0 |
