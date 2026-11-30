# _datajob
Daily data job (runs on GitHub Actions, see .github/workflows/daily-snap.yml).
scan_sniper.py reads Yahoo daily bars and the official EGX market-watch snapshot, make_snap.py turns the result into snap.json.
This folder starts with an underscore, so GitHub Pages does not serve it on the site.
