# FixMyBlock deployment and operations

[Public frontend](https://fixmyblock-liard.vercel.app/) ·
[Canonical GitHub repository](https://github.com/iferdous/FixMyBlock-311) ·
[Vercel deployments](https://vercel.com/ismam-s-space/fixmyblock/deployments) ·
[Production measurements](measurements/deploy-2026-12-07.md)

## Hosting and billing

The Vercel project tracks `main` in the canonical repository. The Vite frontend
and FastAPI container build as two Vercel Services. The frontend calls `/api` on
the same HTTPS domain. The API runs in `iad1`, alongside the dedicated
`fixmyblock-philly-311` Neon project. Preview deployments keep Vercel Authentication.
GitHub Pages can build a saved-demo copy from the same source.

| Service | Plan | Cost and included usage verified December 7, 2026 |
| --- | --- | --- |
| Frontend and API | Vercel Hobby | $0. Up to 2 GB RAM per function, 4 hours active CPU, 360 GB-hours function memory, and 1 million function invocations per month. Container Registry includes 10 GB storage. [Pricing](https://vercel.com/pricing) · [Function limits](https://vercel.com/docs/functions/limitations) |
| Postgres and PostGIS | Neon Free | $0. 1 GB storage, 100 compute unit-hours and 5 GB transfer per project per month. The hosted snapshot and indexes occupy 232,865,792 bytes. [Pricing](https://neon.com/pricing) · [Restore receipt](https://github.com/iferdous/FixMyBlock-311/actions/runs/47933052278) |
| Weekly refresh and uptime probes | GitHub Actions | $0 for standard hosted runners with this public repository. [Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions) |

The deployment stays on free plans. Live service can pause if it exhausts a
provider's allowance. The six bundled cases remain available when the API is
down. The container build fetches the 577 MiB public OpenCLIP checkpoint at the
pinned revision and checks its SHA-256. Its image contains the public model,
application code and aggregate receipts. The browser prepares large uploads to
fit Vercel's 4.5 MB request limit. The standalone API accepts files up to 10 MiB.

## Ship and verify a change

1. Push a branch and inspect the preview's Vercel build and GitHub checks. Review
   the preview in a signed-in session or use `vercel curl` with authorized CLI
   credentials. The `/api/health` endpoint reports model and database status,
   while `/api/ready` requires a loaded classifier and populated 311 history.
2. Release the verified revision to `main`. Check the canonical commit on the
   public deployment. If the public release regresses, roll back to the last
   verified production deployment from the Vercel Deployments page.
3. Measure the API and test the public UI at desktop and mobile widths.

   ```sh
   . ./scripts/ssk-env.sh
   SITE=https://fixmyblock-liard.vercel.app
   .venv/bin/python -m scripts.verify_live_deploy --api-url "$SITE/api" --frontend-origin "$SITE" --rounds 20
   npm --prefix frontend run smoke -- --url "$SITE/" --expect-mode live --verify-inputs
   npm --prefix frontend run smoke -- --url "$SITE/" --expect-mode demo --block-api
   ```

The production outage check blocks `/api` requests in its own browser session.
It exercises the served frontend and bundled results without interrupting other
visitors. The public API will appear unavailable while its model or snapshot
fails readiness. Vercel's runtime logs show startup and database errors.

## Restore and refresh 311 history

Vercel uses the dedicated server-only `FIXMYBLOCK_DATABASE_URL` secret with the
verified direct Neon TLS configuration. It takes priority over any Marketplace
variables. GitHub Actions uses the same direct connection in its encrypted
repository `DATABASE_URL` secret. A Vite variable is used only for the public
API path. Keep database credentials out of the browser bundle and receipts.

The production database was bootstrapped from the SSK's sealed Stage 2 archive
on a hosted runner. [Restore workflow](https://github.com/iferdous/FixMyBlock-311/actions/runs/47933052278)

- For an empty database, upload the age-encrypted history bundle as a draft
  release asset and supply its matching temporary decryption secret. Dispatch
  `weekly-refresh.yml` with `history_asset` set to the asset ID. The restore
  installs PostGIS, restores project tables in a single transaction and reports
  verified row count and physical database size. Remove the transfer copy and
  decryption secret after checking its receipt. The original stays on the SSK.
- A dispatch with no `history_asset` performs the normal incremental refresh.
  It validates medians after refreshing and publishes an aggregate receipt.
  `LIVE_311_REFRESH=true` enables scheduled refresh Sundays at 06:00 UTC and
  hourly public uptime probes at minute 23. Monitor Actions for probe failures.
- The hourly probe avoids continuously waking Neon on a five-minute interval.
  The site displays the upstream 311 watermark. Running a refresh does not imply
  that Philadelphia published newer records.

[Weekly refresh runs](https://github.com/iferdous/FixMyBlock-311/actions/workflows/weekly-refresh.yml) ·
[Uptime probe runs](https://github.com/iferdous/FixMyBlock-311/actions/workflows/live-uptime.yml)
