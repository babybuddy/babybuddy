# WHO head circumference references

Source: [WHO Child Growth Standards, head circumference for age](https://www.who.int/tools/child-growth-standards/standards/head-circumference-for-age).
Downloaded 2026-11-30. Expanded percentile tables, daily age from 0 through 1856 days,
values in **cm**. The bundled CSVs retain Age, P3, P15, P50, P85, P97, rounded to the
source's three decimal places. No extrapolation or synthetic observations.

Original files:

- [Boys XLSX](https://cdn.who.int/media/docs/default-source/child-growth/child-growth-standards/indicators/head-circumference-for-age/expanded-tables/hcfa-boys-percentiles-expanded-tables.xlsx?sfvrsn=c266c88f_7)
  SHA256 `3e4d401a557841a93d56d552889d2778e4ad4e42585c8d768f5514aaf65979ff`.
- [Girls XLSX](https://cdn.who.int/media/docs/default-source/child-growth/child-growth-standards/indicators/head-circumference-for-age/expanded-tables/hcfa-girls-percentiles-expanded-tables.xlsx?sfvrsn=71b282d1_13)
  SHA256 `3e097ab1c73c9b376faea2bde2f10de761efbde486c9d6092a8ef63d21f2a5ff`.

Weight and height references continue using the existing WHO percentile models
and bundled migration data. Clinical interpretation is outside the reporting feature.

## BMI-for-age

Source: [WHO BMI-for-age](https://www.who.int/toolkits/child-growth-standards/standards/body-mass-index-for-age-bmi-for-age), expanded daily percentile tables, downloaded 2026-11-30.
The CSVs retain Age, P3, P15, P50, P85, P97 in kg/m², rounded to three decimals.
No interpolation/extrapolation beyond the source age range (0–1856 days).

- [Boys XLSX](https://cdn.who.int/media/docs/default-source/child-growth/child-growth-standards/indicators/body-mass-index-for-age/expanded-tables/bfa-boys-percentiles-expanded-tables.xlsx): SHA256 `b4b0fdf7d8613e6035a91910e5f554a28276d415ab066c8d49da1521a5cb38a3`.
- [Girls XLSX](https://cdn.who.int/media/docs/default-source/child-growth/child-growth-standards/indicators/body-mass-index-for-age/expanded-tables/bfa-girls-percentiles-expanded-tables.xlsx): SHA256 `b89cfc51dd733f48e63d56d9f66016ccfed7156774b23c745f0f25e909c75e47`.

BMI uses recorded weight and length/height within the five-day application window. The database does not record
measurement posture, so no assumed 0.7 cm standing/lying correction is applied.
The estimate and reference comparison are descriptive, without clinical classification.
Corrected age follows the existing growth-chart behavior when due date is after birth.
