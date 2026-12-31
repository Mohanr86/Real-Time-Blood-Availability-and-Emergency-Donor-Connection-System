# LifeLink Android test app v2

Android 6.0+ test APK (`org.lifelink.test`, version code 2). Opens a bundled, offline five-role simulation immediately. All sample records stay on this device. Patient, donor, hospital, blood bank and administrator dashboards share a request lifecycle. The reference-inspired UI has red action cards, rounded panels, a four-tab dock, profile preferences and a saved dark theme.

Use **Switch role** to move through Patient → Hospital → Blood bank → Donor → Blood bank → Hospital. The blood bank records screening, collection, testing, processing, clearance, reservation and issue. The hospital records receipt. Administrator can review activity and approve a sample account. Reset the simulation under Profile.

**Connection setup** opens a screen for your HTTPS `.onrender.com` address. Connected mode loads the deployed LifeLink web app and requires internet. The deployment must contain the latest frontend changes. No public deployment URL has been verified. Offline mode is a simplified simulation, not the backend or a clinical service. Private chat, real calls, push notifications and device location are not implemented in this small test wrapper.

Build with Android SDK platform/build-tools 35, ECJ 3.38, Java and zip. Set `ANDROID_SDK_ROOT`, `ECJ_JAR`, `APK_KEYSTORE` and `APK_KEY_PASSWORD`, then run `./build.sh /absolute/output.apk`. Keep the signing keystore outside Git and reuse it for updates. The source does not include any credentials, `.env`, private backups or signing keys.

Validation: APK signature and manifest verified. The bundled HTML passed Playwright workflow, persistence, role, profile, dark-theme and 320–768px layout checks. The connected app passed all-five-role mobile smoke tests and the full API workflow. No physical Android device or emulator was available, so installation and Android WebView execution still need device testing.

Serve `assets` on localhost port 3190 and run `.venv/bin/python tests/mobile_offline.py` from the repository root to reproduce offline UI checks. Screenshots are browser captures of the app content, not device captures.

## Direct-login live build

Use `build-live.sh` with `LIFELINK_WEB_URL` set to the verified deployed origin. Live mode has no URL input or connection setup button. It opens the server's login page immediately, provides Retry after a network failure, and exits on Android Back at the root page. The normal build without an origin retains the separate offline test mode. A live build is blocked when the origin is missing. Version code 3 supports updating the earlier signed test installation.
