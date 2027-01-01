# Blood Connect Android test build

Source: https://github.com/Tasfiq17/blood-connect-flutter at 773b956.
This copy uses the owner's supplied Firebase Android client configuration for blood-connect-c821e. Firebase client configuration is embedded in the APK; it contains no service-account private key. Firestore security rules and Firebase Authentication protect access to the backend.

The app routes directly through AuthWrapper, without the five-second splash or any server-address form. Signed-out users see login; signed-in users see their dashboard. Firebase Email/Password sign-in and Firestore must be enabled and configured in the owner's project.

Run the repository's **Build Blood Connect APK** GitHub Actions workflow. It installs Flutter and Java, resolves dependencies, analyzes Dart errors, runs login widget tests and builds a universal debug APK. Download **Blood-Connect-Android-APK** from the successful run's artifacts. Extract and install Blood-Connect.apk on Android. This test APK is debug-signed; it is not a Play Store release. A new runner may generate a different debug signing key, so later test builds may require uninstalling an earlier one, which removes its local app data.

This workflow does not verify live Firebase login, Firestore rules or multi-device request behavior. Those require backend configuration and separate integration/device testing. No success is claimed until a workflow run completes.
