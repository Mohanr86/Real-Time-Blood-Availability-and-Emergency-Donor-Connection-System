# Public mobile simulation on Render Free

[Launch the Render Blueprint](https://render.com/deploy?repo=https://github.com/Mohanr86/Real-Time-Blood-Availability-and-Emergency-Donor-Connection-System)

1. Sign in to Render and authorize the repository if asked. Use the lifelink branch. The Blueprint file is render.yaml in the repository root.
2. Review the single Docker web service, **lifelink-mobile-demo**, and verify the **Free** plan. Choose a Blueprint name if prompted, then create or deploy it. Render generates a key automatically. No private .env file, database credentials or payment for a separate data service are required by this configuration.
3. When the service reports Live, open its assigned HTTPS address in the Render dashboard. Share that address with testers. The launch link creates a deployment and is for the owner only.
4. Check /healthz and all five role buttons. Use Chrome on Android or Safari on iPhone to add the web application to the home screen. An idle free instance can take time to wake.

## Testing

Choose Hospital → Requests to verify the fictional request. Switch to Blood bank → Requests to reserve the first unit. Open Donor → Alerts and accept a future visit before the deadline. Switch back to Blood bank → Appointments to simulate the screening and collection of a second unit of O+ plasma. Record testing, processing and clearance. Reserve the second unit, then issue both labels under Inventory. Acknowledge both under Hospital → Requests. Check Patient for fulfillment and Administrator for the audit trail.

Use only fictional information. Each browser receives temporary training data identified by an HTTP-only cookie. Use **Switch role** on the same browser to keep the case. Different devices and browser profiles have independent simulations. Records can disappear after a restart, redeploy or two hours. The simulation has a cap of 100 concurrent browser sessions and is intended for small academic groups. Free hosting quotas and service availability apply. Access is public, so do not enter any medical, contact, password or real location data.

## Scope

The Docker image serves the installable React frontend and FastAPI with WebSockets in a single process. It uses temporary SQLite databases instead of the operational PostgreSQL deployment. Only this build uses the role picker. Regular account registration, password changes, real push notifications, staff onboarding and external background jobs are disabled. Forecasts use synthetic history. No clinical use or production security assurances. The standard authenticated Compose build remains separate.

## Local check

Build from the repository root using Docker. Do not use an operational signing key.

```sh
docker build -f Dockerfile.demo -t lifelink-demo .
docker run --rm -p 127.0.0.1:3187:10000 -e LIFELINK_KEY="$(openssl rand -hex 32)" lifelink-demo
```

With the Python test environment, Playwright and Chromium installed, run `python tests/render_smoke.py 3187` in a second terminal. It only contacts a local instance and verifies per-browser isolation, demo authentication, reservation, release, partial and full receipt, a sample forecast, WebSockets and all five mobile dashboards.
