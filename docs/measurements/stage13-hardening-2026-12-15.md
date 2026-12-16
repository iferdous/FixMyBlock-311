# Stage 13 hardening gate

Verified on December 15, 2026 (Central Time). The [live deployment](https://fixmyblock-liard.vercel.app/)
passed the automated production checks below. Physical-phone and audible VoiceOver
checks remain open. All production requests used synthetic or approved demo content.

## CI and fixed photo check

[Main CI](https://github.com/iferdous/FixMyBlock-311/actions/runs/49718654491) passed on
Ubuntu and macOS. Each runner passed 173 Python unit tests, skipped 12 marked
integration tests, and passed the frontend tests and build. Coverage of
`backend/app` and `ml` was **70%** on both runners, reported without a threshold.

On Ubuntu, `python -m ml.evaluate --smoke` scored **20/20** with the pinned checkpoint
and v1 prompts. The 10-percentage-point allowance below the 96.7% Stage 4 reference
sets the passing floor at 86.7%. This is a regression check for the evaluation workflow.
The [fixture](../../ml/stage4_smoke.json) records 20 reviewed Stage 4 IDs across all
six supported categories. CI refetches their licensed Wikimedia versions and
checks the SHA-256 of each normalized image before inference. Two initial
thumbnails failed that check. The next eligible, previously cleared ID of the
same category replaced each one before scoring. Full Stage 4 data and locked
evaluation results still follow the [Stage 4 procedure](../zero-shot.md).

## Production upload and API checks

| Check | Observed result |
| --- | --- |
| 12 MiB JPEG multipart upload | HTTP 413 from Vercel with `FUNCTION_PAYLOAD_TOO_LARGE`. |
| 10 MiB original through the browser | The 10,485,760-byte JPEG was prepared as a 701,440-byte upload. The live API returned HTTP 200 and three suggestions. The standalone API unit test also accepted an exact 10 MiB file. |
| Plain text named `.jpg` and sent as `image/jpeg` | HTTP 415 with `UNSUPPORTED_MEDIA_TYPE`. |
| JPEG containing synthetic EXIF GPS | HTTP 200, three suggestions, `Cache-Control: no-store`, and no GPS or EXIF fields in the response. The model-boundary test checked empty image metadata and prevented disk spooling of the original. |
| 31 classify requests from one client in 5.25 seconds | Request 31 returned HTTP 429 with app code `RATE_LIMITED` and `Retry-After: 55`. The tested sliding window runs per API process. |
| CORS preflight | HTTP 200 with the exact production frontend origin. The unrelated origin returned HTTP 400 with `CORS_NOT_ALLOWED` and no `Access-Control-Allow-Origin`. |

Vercel has a [4.5 MB function request limit](https://vercel.com/docs/functions/limitations#request-body-size).
The site prepares photos in the browser before sending them. Run
`pytest -q backend/tests/test_classify.py` for the local upload and metadata regression tests.

## Secrets and dependencies

```sh
git grep -IlEi -e 'sk-[[:alnum:]_][-[:alnum:]_]{20,}' \
  -e '(^|[^[:alnum:]_])api_?key[[:space:]]*[:=]' \
  -e 'password[[:space:]]*=' \
  -e 'DATABASE_URL[[:space:]]*=[[:space:]]*postgres(ql)?://' -- .
git ls-files | rg '(^|/)\.env($|\.)'
gitleaks git --no-banner --redact=100 .
pip-audit --disable-pip --no-deps -r requirements.txt
npm --prefix frontend audit
```

The pattern check matched two files. `.env.example` contains a local placeholder
and the API benchmark uses a disposable runner-only database credential.
The environment-file search returned only `.env.example`. Gitleaks found
**zero leaks** in Git history. The Python audit identified two distinct advisory
IDs for setuptools 79.0.1. The rerun at 84.1.0 found **zero known vulnerabilities**
across 57 pinned Python packages. The npm audit found **zero known vulnerabilities**
across 169 frontend dependencies.
[Setuptools release](https://pypi.org/project/setuptools/84.1.0/) ·
[GitHub advisory](https://github.com/advisories/GHSA-xmj3-9gf7-h52w)

## Keyboard, screen reader, and mobile

- The recorded tab sequence was the official 311 link, all six demo photos, Upload
  a photo, Take a photo, text-mode toggle, selected category, and Report to Philly
  311. Each stop had a visible focus ring. Arrow keys moved selection and focus
  among the three native buttons in the category group.
- Chromium's accessibility tree exposed the selected Top-1 category and the live
  text “Median 25.8 days based on 337 closed reports in 19143.” All seven demo
  image elements had nonempty alternative text. Audible VoiceOver is pending.
- WCAG contrast on paper `#f5f4ef` was **15.91:1** for ink `#171a19`,
  **7.58:1** for accent `#205747`, and **7.15:1** for review `#89391f`.
  All three exceed 4.5:1. [WCAG contrast minimum](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)
- A fresh 375 px Chromium touch context showed the first card in **0.28 s** and
  switched demo results in **1.06 s**, with **0 px** horizontal overflow. It
  confirmed card order, map canvas and zoom control below the cards, and the
  official 311 link destination. An initial pass with the desktop map still running
  took 3.68 s to first card. The measured rerun closed the desktop context before
  opening the mobile one.
- With the API blocked, the 375 px viewport showed **Saved demo only**, rendered
  all six saved cases, and had zero horizontal overflow. The first card appeared
  in **0.64 s**.
- A physical phone still needs to open the camera and 311 form and verify the
  first-load and camera-to-result timing, map, fallback badge, and absence of sideways
  scrolling. Record the phone model and network type.

Run the production checks again with `npm --prefix frontend run smoke -- --url
https://fixmyblock-liard.vercel.app/ --expect-mode live --verify-inputs
--verify-accessibility`. For the saved-demo run use `--expect-mode demo --block-api
--verify-accessibility` in place of the live options. Machine-readable execution
receipts are stored under `runs/stage13/` on SSK.
