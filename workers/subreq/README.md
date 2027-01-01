# egx-subreq

Records every subscription request from the site, independently of the WhatsApp step.

- `POST /req` — body `{name, phone, pkg, price, code}`. Validates an Egyptian mobile (`01` + 9 digits),
  stores `{name, phone, pkg, price, code, ts, ua}` in KV under `req:<id>`, mirrors it to `last`,
  and sends a Telegram message when `TG_TOKEN` and `TG_CHAT` secrets are set.
  Answers `{ok:true, id}` or `{ok:false, err}`.
- `GET /list?k=<ADMIN_KEY>` — every stored request, newest first.
- `GET /last?k=<ADMIN_KEY>` — the most recent one.

CORS allows `https://egxlens.github.io` only. Secrets (`ADMIN_KEY`, `TG_TOKEN`, `TG_CHAT`) are set in the
dashboard, never in this repo.
