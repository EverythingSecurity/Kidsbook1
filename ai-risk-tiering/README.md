# AI Initiative Risk Tiering

Web app + API that tiers any AI initiative (Low / Medium / High / Critical) and then
re-tiers it after crediting the security controls in place.

## How it works
1. **Inherent tier** — rate four factors 1-4:
   | Factor | Weight | Asks |
   |---|---|---|
   | Data Sensitivity | 30% | most sensitive data touched |
   | Privileges & Autonomy | 30% | what the AI can do/act on |
   | Exposure & Input Trust | 25% | who reaches it, how trusted its inputs are |
   | Business & Safety Impact | 15% | consequence of wrong/manipulated output |

   Weighted mean → tier (<1.75 Low, <2.5 Medium, <3.25 High, else Critical), with a
   **worst-factor floor**: one factor at 4 ⇒ ≥ High; two or more ⇒ Critical.
2. **Controls** — each factor has 6 controls (mapped to OWASP LLM Top 10, NIST AI RMF,
   ISO 42001, EU AI Act). Maturity: none = 0, partial = 0.5, full = 1.
   Factor effectiveness `E = min(70%, 1 − Π(1 − wᵢ·mᵢ))` (diminishing returns, never 100%).
3. **Residual tier** — `residual = max(floor, 1 + (inherent−1)(1−E))`; a factor rated 4
   can never fall below Medium through controls alone. Composite + worst-factor rule are
   re-applied. The app also ranks the control gaps that would cut residual risk most, and
   shows the governance (approval, review cadence) the residual tier requires.

Tune weights/controls in `app/catalog.py`; logic is in `app/engine.py`.

## Run locally
```bash
pip install -r requirements.txt pytest
pytest -q
gunicorn -b 127.0.0.1:8000 app.main:app     # http://127.0.0.1:8000
```
API: `GET /api/catalog`, `POST /api/assess` (`{name, owner, description, factors:{data,privilege,exposure,impact: 1-4}, controls:{<id>: none|partial|full}}`), `GET /healthz`.

## Deploy to Azure
Option A – App Service (code deploy, Bicep-provisioned, managed identity, HTTPS-only, TLS 1.2, App Insights):
```bash
az login
./deploy.sh <globally-unique-app-name> [resource-group] [location]
```
Option B – container: `docker build -t airisk .` then push to ACR and point an App Service /
Container Apps instance at it (listens on 8000, runs as non-root).
CI: copy `.github/deploy.yml.example` to the repo-root `.github/workflows/` (OIDC login, no stored secrets).

## Secure access (do this before sharing the URL)
The app has no built-in login. Enable Microsoft Entra authentication ("Easy Auth"):
`az webapp auth microsoft update -g <rg> -n <app> --client-id <app-reg-id> --issuer https://login.microsoftonline.com/<tenant>/v2.0`
and set unauthenticated action to *Return 401/Redirect*. Optionally restrict by IP or Private Endpoint.
Saved assessments live only in the user's browser (localStorage); nothing is stored server-side.
