# F-001: Frontend XSS Exposure Review and Cookie-Migration Plan

**Review date:** 2027-01-01  
**Reviewed source:** `main` at `6dc2d3e87fc2aed53d41c439d9617b8426b5836c`  
**Scope:** Frontend source, frontend entry point and dependencies, API auth-token handling, API security headers, Render deployment manifest, corpus source-reference validation.  
**Review type:** Static source review. No deployed browser, staging environment, DAST or penetration test was available in this review.

## Executive finding

- **Confirmed exposure:** the bearer access token is stored in browser `localStorage` under `rahat_oyren_token` and read by every API request in `frontend/src/api.js`. Any successful same-origin JavaScript execution can read and exfiltrate that token. This is a token-exposure design risk, not proof that an exploitable XSS vulnerability currently exists.
- **No direct executable-HTML sink was found in the inspected frontend source:** repository searches did not locate `dangerouslySetInnerHTML`, `innerHTML`, `outerHTML`, `eval(`, `new Function(`, `window.open(` or `postMessage`. Dynamic API/user content inspected in React components is rendered through JSX text interpolation, which React escapes by default.
- **Defense-in-depth gap:** no Content-Security-Policy was found in the frontend HTML/deployment configuration or the API security middleware. The API middleware sets `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` and API `Cache-Control`; it does not set CSP. These API response headers do not establish a CSP for the separately hosted static frontend.
- **Conclusion:** F-001 remains valid and high priority because token theft has high impact if script execution is achieved. This review does not establish a currently exploitable XSS path. Keep the endpoint authorization controls; proceed with a separately tested CSP/XSS hardening change and a designed HttpOnly-cookie migration.

## Evidence reviewed

| Area | Evidence | Observation |
|---|---|---|
| Token storage | `frontend/src/api.js` — `getToken`, `setToken`, `clearToken` | `localStorage.getItem/setItem/removeItem('rahat_oyren_token')`; `apiRequest` and `downloadFile` attach the token as a Bearer header. |
| Frontend entry point | `frontend/index.html`, `frontend/src/main.jsx` | One local Vite module entry; no third-party script tag was found in the HTML entry point. |
| Frontend dependencies | `frontend/package.json` | Runtime dependencies listed are React and React DOM; no analytics, tag manager or HTML-rendering library is declared. |
| HTML injection sinks | Repository searches for `dangerouslySetInnerHTML`, `innerHTML`, `outerHTML`, `eval(`, `new Function(` | No matches were returned. This is a source-search result, not proof against all runtime injection. |
| Dynamic external link | `frontend/src/RahatAITab.jsx` source list | `curriculum_source_reference` is rendered as an anchor with `target="_blank"` and `rel="noopener noreferrer"`. Corpus validation requires verified curriculum references to use HTTPS, but the frontend schema field itself is a string and no frontend URL-scheme guard was found. |
| Backend source validation | `backend/app/services/rahat_ai/corpus/validation.py` | Verified curriculum references are rejected unless parsed as HTTPS URLs with a network location. This applies to the validated corpus path; do not assume it sanitizes every possible future API source. |
| API security headers | `backend/app/main.py`; `backend/tests/test_api_security_headers.py` | Tests cover nosniff, frame denial, referrer policy and no-store. CSP is absent. |
| Static hosting configuration | `render.yaml`; `frontend/vite.config.js` | Static site build/publish is configured; no frontend response-header/CSP configuration was found in the reviewed manifest. |
| Frontend automated tests | `frontend/package.json` | Only `build` is defined; no frontend unit/security test script is configured. |

## Threat assessment

### What an attacker would need

A token theft attack through this design requires a script-execution path in the trusted Rahat Öyrən origin (for example, stored/reflected DOM XSS, a compromised dependency, or an unsafe third-party script). Once that occurs, the current bearer token is readable by JavaScript and can be sent to an attacker-controlled endpoint.

### Source review observations

1. The React components inspected render user-facing values such as names, document content, messages and API error strings as JSX text rather than injecting raw HTML.
2. No explicit raw-HTML rendering API or dynamic script construction was found in the repository search.
3. The only dynamic `href` match found in the frontend search is the curriculum source reference. The current corpus validator requires HTTPS for a verified reference and the anchor uses `noopener noreferrer`; nevertheless, add a frontend allowlist helper that accepts only absolute HTTPS URLs and rejects credentials, non-HTTPS schemes and malformed values before rendering.
4. No Content-Security-Policy was found. CSP should be deployed in report-only mode first, with a nonce/hash-based script policy compatible with the built Vite assets; avoid adding `unsafe-inline` or `unsafe-eval` merely to make the policy pass.
5. No browser-level XSS payload suite was run. The absence of obvious sinks in source is not a substitute for testing user-controlled strings from registration, class/document content, AI responses, question prompts, feedback and imported corpus metadata in a real browser.

## Required XSS verification before changing token storage

Create a dedicated implementation PR after agreeing the test plan. It should include:

- A frontend-safe external URL helper for curriculum source links; reject `javascript:`, `data:`, `vbscript:`, protocol-relative URLs, credentials in URLs and malformed values.
- Browser tests that render representative untrusted strings in every content surface and assert that markup/script/event-handler payloads remain inert.
- Tests for AI output, school document content, question prompts, display names, API error messages and corpus source metadata.
- A CSP report-only deployment with violation collection that does not collect student content or tokens; review legitimate violations before enforcement.
- Dependency and build artifact review for unexpected inline scripts, remote scripts and unsafe evaluation requirements.
- A security-header check against the actual static frontend origin, not only the API origin.

## HttpOnly cookie migration plan (design only — do not implement in this review)

The migration changes authentication transport and CSRF assumptions. Do not simply replace `localStorage` with `document.cookie`; the cookie must be inaccessible to JavaScript.

### Phase 0 — deployment and threat-model decisions

- **Confirmed deployment constraint:** `render.yaml` defines the frontend static site and API as separate Render services. If their production origins remain the default separate `*.onrender.com` hostnames, they are different sites for cookie `SameSite` purposes. In that topology, `SameSite=Lax` cookies will not accompany cross-site `fetch` requests from the frontend to the API. Setting `SameSite=None; Secure` is not a reliable solution because browsers and privacy settings may block third-party cookies. Do not start cookie-auth rollout on that topology.
- Before implementing cookie authentication, choose and deploy one of these architectures: (a) a shared registrable custom domain with sibling origins such as `app.example.az` and `api.example.az` (same-site, while remaining cross-origin and requiring exact credentialed CORS); or (b) a same-origin reverse proxy/BFF so browser requests and cookies stay on the frontend origin. Verify actual DNS, TLS, browser cookie behavior and production routing before choosing `SameSite` attributes. Prefer host-only API cookies for the sibling-subdomain design; a same-origin proxy may issue a host-only cookie on the app origin.
- Record the chosen architecture, browser support matrix and rollback path as an explicit prerequisite before any cookie code is merged.
- Confirm exact frontend and API production origins, whether they are same-site, and whether the API can issue a host-only cookie on its own origin.
- Keep the API cookie host-only; avoid a broad parent-domain cookie unless cross-subdomain sharing is demonstrably required.
- Select `SameSite=Lax` for a same-site frontend/API deployment where compatible. If the actual deployment is cross-site and requires `SameSite=None`, require `Secure` and document the increased third-party-cookie/browser compatibility constraints.
- Define logout, password reset, account deactivation, `auth_version` invalidation, expiry and token rotation semantics before changing the client.

### Phase 1 — backend cookie support behind a controlled rollout

- Issue the access credential as `HttpOnly; Secure; SameSite=...` with a narrow `Path`, explicit expiry and no JavaScript-readable duplicate.
- Clear the cookie on logout and all session-revocation paths.
- If cookie authentication is enabled, add CSRF protection for state-changing methods (synchronizer token or correctly implemented double-submit token), validate `Origin`/trusted `Referer` as defense in depth, and reject cross-origin requests not on the exact allowlist.
- Update CORS to allow credentials only for exact production frontend origins; never combine credentialed CORS with wildcard origins.
- Keep the existing Bearer path only for a short, explicitly bounded migration window if needed; do not silently leave both transports enabled indefinitely.

### Phase 2 — frontend transport and regression coverage

- Send cookies with `credentials: "include"` only to the configured API origin.
- Remove JavaScript token reads/writes and the `Authorization: Bearer` header once cookie auth is confirmed.
- Add browser integration tests for login, refresh/expiry if applicable, logout, password reset, invitation acceptance, inactive-account revocation, CSRF rejection, CORS rejection and concurrent requests.
- Verify that no token is exposed through localStorage, sessionStorage, URL parameters, browser logs, error messages or analytics.

### Phase 3 — rollout and retirement

- Deploy backend cookie support first with explicit monitoring and rollback criteria.
- Deploy the frontend change and verify real browser behavior on supported mobile and desktop browsers.
- After all active clients have migrated, remove Bearer fallback and delete legacy token keys on the client as part of the final migration.
- Revoke outstanding legacy tokens where operationally safe, and confirm logout/password-reset/account-disable invalidation.
- Keep XSS defenses even after cookie migration: HttpOnly reduces token exfiltration but does not stop an XSS payload from performing authenticated actions in the victim's browser.

## Decision and status

- F-001 remains **OPEN / HIGH**.
- XSS exploitability: **NOT CONFIRMED by this static review**.
- Token exposure on successful same-origin script execution: **CONFIRMED by source**.
- CSP: **NOT FOUND in reviewed frontend/static-host configuration**.
- HttpOnly migration: **PLAN ONLY; NOT IMPLEMENTED**.
- Do not mark this finding resolved until browser-level XSS tests, deployed CSP verification, cookie/CSRF integration tests and legacy-token retirement are complete.
