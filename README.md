# Kindle dashboard

Landscape e-ink dashboard (clock, Auckland weather, 4-day forecast, Waitematā tides) for a jailbroken Kindle Paperwhite 3.

- `render.py` draws the picture with Pillow from Open-Meteo data (no API key). `python render.py --sample --out out` works offline.
- `.github/workflows/render.yml` re-renders every 15 minutes and commits `out/` (dashboard.png, clock digit tiles, clock.env).
- `kindle/dashboard/dash.sh` runs on the Kindle: downloads the picture every 15 min, redraws HH:MM every minute from the digit tiles, keeps the front light off and Wi-Fi off between downloads.
- `kindle/extensions/dashboard/` is a KUAL menu with Start / Stop.

## Install on the Kindle
Copy `kindle/dashboard/` to the Kindle's root as `dashboard/`, and `kindle/extensions/dashboard/` into its `extensions/` folder. Then open KUAL › Dashboard › Start dashboard.

The repository has to be public so the Kindle can download `out/dashboard.png` without a login.
