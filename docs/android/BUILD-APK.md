# Rahat Öyrən Android APK

The Android app wraps the existing React/Vite frontend with Capacitor. The FastAPI backend remains a separate HTTPS service; the APK does not embed API credentials or a database.

## Build an installable APK

1. In GitHub, open **Settings → Secrets and variables → Actions → Variables**.
2. Add a repository variable named `RAHAT_API_BASE_URL`.
3. Set its value to the current production API origin: `https://rahat-oyren-api-7fmb.onrender.com` (origin only, without a trailing slash or `/api` path). Re-check the Render service URL if the API service is renamed.
4. In the Render API service, update `CORS_ORIGINS` to include the exact Capacitor Android origin `https://localhost` alongside the existing approved web origins. Preserve the existing origins; do not replace them with only `https://localhost`. The API's production CORS validation accepts exact HTTPS origins.
5. Open **Actions → Android APK → Run workflow**.
6. When the workflow succeeds, open the run's **Artifacts** section and download `rahat-oyren-android-debug-apk`.
7. Extract the ZIP and install `app-debug.apk` on an Android device. Android may ask to allow installation from the app used to open the file.

The workflow builds the web bundle, generates the Capacitor Android project, compiles a debug APK, and uploads it as a 14-day artifact. It does not publish a release or deploy the backend.

## Technical details

- App name: Rahat Öyrən
- Android application ID: `az.azerr.rahatoyren`
- Web bundle: `frontend/dist`
- Native wrapper: Capacitor 9.1.1
- Android minimum SDK: Capacitor's supported default (API 26+)
- API base URL: build-time `VITE_API_BASE_URL`, sourced from the GitHub Actions repository variable above

## Release signing

The workflow intentionally creates a debug APK for internal testing. A public/release APK or Google Play AAB must be signed with a protected Android upload/release keystore. Do not commit keystore files or passwords. Add signing only after the release owner supplies and protects the signing credentials.

## Pilot and child-safety gate

An installable APK does not mean the service is approved for real students. The current pilot blockers in `docs/STATUS.md` remain in force: legal review, school and parent/guardian consent, data lifecycle and retention controls, provider data-transfer review, backup/restore and monitoring checks, and the remaining AI safety/teacher-review work. Use synthetic accounts and data until those gates are formally closed.
