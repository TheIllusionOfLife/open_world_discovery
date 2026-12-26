# Ten-minute indoor measurements

Luis Candanedo (2017), [Appliances Energy Prediction](https://doi.org/10.24432/C5VC8G), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). These records describe a single Belgian dwelling.

The derived CSV keeps the 136 complete calendar days in source order, dropping the two partial days. It retains T and RH for indoor sensors 1–5 and 7–9. For each date and channel the 138 characters run from 01:00 through 23:50 in ten-minute steps. Each bit says whether the recorded value strictly exceeded its reading one hour earlier. Neighboring comparisons overlap. We use neither the appliance target nor weather data. The first eight days are for development only.

To check the transformation, run from the repository root with a new output path. The script checks the source and derived digests. Offline replay needs only the tracked CSV.

```sh
mkdir -p runs/381
curl -fL 'https://archive.ics.uci.edu/static/public/374/appliances+energy+prediction.zip' -o runs/381/energy.zip
uv run python -c 'import room_order as r; r.extract("runs/381/energy.zip", "runs/381/check.csv")'
cmp runs/381/check.csv evidence/room_rises.csv
```
