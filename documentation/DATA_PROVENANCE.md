# Data sources, processing, and access

The project keeps the original hourly grid export in [`data/raw/`](../data/raw/) and the resulting daily table in [`data/processed/`](../data/processed/). The other three input snapshots remain in the original project archive. [Input hashes and data quality audit](../results/metrics/data_audit.json) · [Original-file checksum manifest](ORIGINAL_CHECKSUMS.sha256)

| Archived input | Publisher or provenance | Coverage and use |
| --- | --- | --- |
| [`open-meteo-33.50N5.12W1648m USED.csv`](<../data/raw/open-meteo-33.50N5.12W1648m USED.csv>) | Open-Meteo Historical Weather API | 191,376 hourly grid records, 2005-01-01 00:00 to 2026-10-31 23:00 GMT. Primary input to every statistical and prediction result. |
| `Ifrane_60160_observed_monthly_2022-11_to_2026-10.csv` | JMA ClimatView, Ifrane station 60160 | 48 monthly rows from November 2022 through October 2026. Used for mean temperature (°C) and monthly precipitation (mm). |
| `Ifrane_60160_observed_hourly_2026-09-15_to_2026-11-27.csv` | Infoclimat, Ifrane station 60160 | 1,619 rows dated 15 September–27 November 2026. Used for air temperature (°C) and relative humidity (%). |
| `Ifrane_2022-2026_sparse_verified_DGM_events.csv` | Project compilation of published measurements attributed to Morocco's Direction Générale de la Météorologie (DGM) | 74 measurements, comprising 37 snow heights (cm), 32 rain totals (mm), and five temperature extremes (°C). The comparison selects five Ifrane-city snow heights. |

## Primary grid and daily table

The original notebook records a requested location of 33.5267° N, 5.1102° W with terrain-optimized land selection. The CSV preamble records 33.497364° N, 5.1237793° W, elevation 1,648 m, and a fixed GMT offset of zero seconds. The notebook suggests the API's Best Match option, which can use ERA5, ERA5-Land, and ECMWF IFS. The export lacks the full request and the upstream product for individual hours. Model lineage, revision history, and availability at the nominal issue time remain unknown. [Historical Weather API documentation](https://open-meteo.com/en/docs/historical-weather-api)

| Source quantity | Unit | Daily operation or use |
| --- | --- | --- |
| 2 m air temperature | °C | Mean, min, and max (`Tmean`, `Tmin`, `Tmax`) |
| 2 m dew point and 2 m wet-bulb temperature | °C | Means (`Td`, `Tw`) |
| 2 m relative humidity and total cloud cover | % | Means (`RH`, `Cloud`) |
| Surface pressure | hPa | Mean (`Pressure`) |
| 10 m wind speed | km/h | Mean (`Wind`) |
| Total precipitation | mm water equivalent | Sum (`P`) |
| Fresh snowfall | cm | Sum (`A`), then event indicator `S` |
| Rain and snow depth | mm and m | Screened. Rain is liquid precipitation. Depth is the snow already on the ground. |
| 100 m wind speed, 10 m and 100 m wind direction, and low, mid and high cloud | km/h, degrees, and % | Screened. Excluded from the daily table. |

The loader checks units, GMT metadata, numeric finiteness, missing values, duplicate timestamps, continuous aligned hours, and 24 rows per date. It screens humidity and cloud percentages, directions, nonnegative amounts and speeds, rain up to the total precipitation, and broad temperature and pressure bounds. Invalid primary records stop execution. The archive passed these checks and required no imputation or gap filling. Air temperature ranged from −14.0 to 36.4 °C, pressure from 810.8 to 855.8 hPa, hourly snowfall reached 5.53 cm, and maximum depth was 0.38 m. The full audit records every variable's range and checks.

Aggregation follows the original notebook's **displayed GMT timestamp date**. The provider labels accumulations with the end of the preceding hour, so the 00:00 record contributes to the displayed date. A physical midnight-to-midnight interval under a different convention would require a different target and an end-boundary record. The fixed offset avoids shifts in local civil time. Hourly snowfall is summed as integer hundredths of a centimeter. `S` is 1 when `A` is strictly positive. This precision also supports exact comparisons at 0.1, 0.5, and 1 cm. The counts match the original notebook. [Processed daily table](../data/processed/daily.csv)

## Station and event comparisons

- **Monthly JMA.** Join on calendar month. Mean temperature is the mean of daily grid means within the month, and precipitation is the sum of daily totals. Missing comparisons are dropped separately per variable, leaving 45 valid pairs for each variable. [JMA station 60160](https://www.data.jma.go.jp/tcc/tcc/products/climate/climatview/graph_mkhtml.php?d=0&e=0&k=0&m=3&n=60160&r=1&s=1&y=2026)
- **Hourly Infoclimat.** Join on exact GMT timestamp. The 1,026 overlapping dates and times yield 1,026 valid pairs for each analyzed field. Unparseable observations become missing and are excluded pairwise. Humidity errors are in percentage points. [Infoclimat station 60160](https://www.infoclimat.fr/observations-meteo/temps-reel/ifrane/60160.html)
- **DGM-attributed reports.** The project matches Ifrane-city snow heights by reported end date. Published reports cover differing intervals and locations, and a measured height can include earlier snowfall. Dates lacking a report have no class assignment. [City event results and report links](../results/tables/dgm_city_snow.csv)

These comparisons use observations that differ from grid estimates in location, elevation, and measurement practice. They support agreement checks for specific quantities and event-date coincidences. The project has no continuous independent series of fresh-snow days and no-snow days. Station and DGM comparisons are excluded from fitting, selection, calibration assessment, and test scoring.

The primary evaluation uses the dates in the supplied archive through 31 October 2026. A sensitivity check through 26 August omits 66 supplied negative days and preserves all 91 positive days. The project has not independently retrieved and reconciled every provider record. [Test scores by period](../results/metrics/test_by_period.csv)

## Redistribution and acquisition

- **Open-Meteo.** Weather data by Open-Meteo under CC BY 4.0. The public hourly CSV is an unchanged copy of the archived export. The daily table, statistics, models, and plots use the aggregation and analysis described here. For a new extract, select the requested coordinates, dates, GMT, and the 17 listed hourly fields in the Historical Weather API. Select temperature in °C, wind speed in km/h, precipitation in mm, and the documented land grid option. The original model configuration is unknown and a new export can differ. Use the bundled snapshot for the exact grid replay. [Open-Meteo terms](https://open-meteo.com/en/terms) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- **JMA monthly observations.** The Tokyo Climate Center notice calls for source acknowledgment and offers no general redistribution grant for this specific ClimatView snapshot. Obtain a copy for local use from the original project archive under applicable terms or select Ifrane 60160 and export the relevant months from ClimatView. The current export can differ in schema, values, and missingness. [JMA copyright notice](https://ds.data.jma.go.jp/tcc/tcc/notice.html) · [ClimatView export instructions](https://www.data.jma.go.jp/tcc/tcc/products/climate/climatview/outline.html)
- **Infoclimat hourly observations.** Its export service describes permitted use and access by purpose, and a redistribution grant for the supplied Ifrane snapshot could not be established. Use the originally authorized copy locally or request the station 60160 extract for the dates above through Infoclimat's export service under its applicable terms. Verify the time zone and field format before attempting a comparative run. [Infoclimat export and reuse terms](https://www.infoclimat.fr/opendata/index.php)
- **DGM-attributed event compilation.** The original 74-row compilation stays in the local archive because redistribution permission is unconfirmed. For exact replay, use the original compilation through authorized access. For an independent reconstruction, the paper's bibliography and the city-event comparison identify the published reports used for the five city snow heights. This reconstructs only those five comparisons. [Paper bibliography](../paper/editable_source/references.tsv) · [City comparison](../results/tables/dgm_city_snow.csv)

The raw supplementary CSVs and the generated station-level paired observations CSV are kept outside version control. The published aggregate agreement statistics, five cited city-event comparisons, and research figures are included. To run all comparisons locally, put the four exact inputs together in the ignored `data/local/` directory or pass an explicit path to another authorized input directory. The full [reproduction guide](REPRODUCIBILITY.md) gives the checksum check and commands.

The Open-Meteo license applies to its weather data. A separate project-wide license for the code or paper has yet to be selected.
