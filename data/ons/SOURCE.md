# Census 2021 extracts

These two files are region-level tables from the Office for National Statistics
Census 2021 bulk release on Nomis, kept so the client panel can be rebuilt offline.

| File | Table | Unit | Geography |
| --- | --- | --- | --- |
| `census2021-ts009-rgn.csv` | TS009 sex by single year of age | Person | English regions and Wales |
| `census2021-ts054-rgn.csv` | TS054 tenure | Household | English regions and Wales |

Downloaded from:

- https://www.nomisweb.co.uk/output/census/2021/census2021-ts009.zip
- https://www.nomisweb.co.uk/output/census/2021/census2021-ts054.zip

Nomis bulk page: https://www.nomisweb.co.uk/sources/census_2021_bulk

Contains public sector information licensed under the
[Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).

The zips' own metadata leave the License field blank. ONS census outputs
published through Nomis are used here under that OGL. Counts include the
Census 2021 disclosure controls (record swapping and cell-key perturbation),
so a small cell need not be the true count.

TS009 is summed to adults 18+ using the single-year columns only (banded
columns in the same file are not added). "East" is the East of England region.
Tenure uses the mutually exclusive household categories; council and housing
association are kept together as "Social rented", which is what ONS recommends
because respondents confuse the two landlords.
