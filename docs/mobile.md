# LifeLink on a phone

## Try it without a server

Open demo/tour.html from the project with its neighboring frontend directory intact, or download the self-contained LifeLink-demo.html file. Use a browser that supports scripts. The tour lets one person play all five roles. Tap the large action, switch roles when prompted and follow the sample request to completion. Restart discards the progress. It has no network calls, sign-in, real records or live alerts.

## Use the shared application

The web application adapts to phone screens. Sign in or create a patient or donor account. Hospital and blood bank registrations require approval. The administrator account is created from the server terminal. The phone home screen shows the main tasks. More contains secondary pages, settings where applicable, and Sign out. Phone numbers in bank search open the device dialer when valid.

For sharing an academic test installation, use a dedicated server with Docker Compose and a DNS name you control. Use synthetic data only. Complete the first-install secret step in README.md with fresh keys on that server. Do not copy private backups, test credentials, existing .env files or local databases. Point DNS to the host and allow inbound TCP 80 and 443. Set LIFELINK_DOMAIN in the new .env to the hostname only, without a scheme, path or port. Leave ntfy credentials unset for simulations. The gateway obtains HTTPS certificates for the configured domain. Never expose the database or Redis. Review security limitations in report.md before opening registration.

```sh
docker compose -f compose.yaml -f compose.https.yaml up -d --build
docker compose exec api python -m backend.main
docker compose -f compose.yaml -f compose.https.yaml ps
```

Share the HTTPS address only after checking TLS, sign-in, WebSocket updates and account isolation. First load requires internet. On Android use Chrome's Install app or Add to Home screen. On iPhone use Safari → Share → Add to Home Screen. No app store is required for this route. If the browser offers no installation action, verify that the origin is HTTPS and open the page in the device browser outside any embedded viewer.

The service worker returns an offline message on failed navigation. It does not store inventory, patient records or tokens in a cache. An active screen may show old values during disconnection. Check Connected before acting and always coordinate urgent requests by phone.

## Expo client

The native shell shares the same responsive application and server. Configure EXPO_PUBLIC_WEB_URL at build time to the trusted HTTPS origin only. In mobile run npm ci and npx expo export --platform all. Public Expo variables must never contain credentials. App signing, provisioning and physical-device testing are separate steps. JavaScript export alone cannot be installed as an APK or IPA. Remote alerts and clinical approvals require separate validation.

## Phone screenshots

[Sign in](phone-login.png) · [Patient home](phone-patient.png) · [Hospital review](phone-hospital-detail.png)

Screenshots use a local simulation and include no authentication credentials.
