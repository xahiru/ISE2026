# erbs_mobile

EBRS customer mobile application built with Flutter. Customers can browse
bicycles and stations, scan to start a rental, view rental/payment history, and
manage their name and sign-in session. Administrative functions belong to the
separate web dashboard.

## Requirements and features

- Flutter 3.47.5 and Dart 3.13.4 (the versions used for this project).
- Android Studio/Android SDK for Android development; Xcode and macOS are
  required for iOS builds.
- Customer authentication uses the documented JWT API. There is no refresh
  token endpoint.
- Rental fees, rental status, payment status, and profile values are read from
  the backend. The app does not estimate final rental fees.
- Profile editing currently changes the customer's name only. The API has no
  password-change or avatar-upload endpoint.
- Stripe is configured for test-mode Payment Sheet. The app never contains
  Stripe secret keys; successful payment status is confirmed by the backend.

## Local development on Windows

Install Flutter at `C:\flutter` and the Android SDK at `C:\Android\Sdk`, then
open this project folder in VS Code. Add `C:\flutter\bin` and
`C:\Android\Sdk\platform-tools` to your Windows `PATH` if they are not already
available.

```powershell
flutter --version
dart --version
adb devices
flutter pub get
flutter run -d emulator-5554
```

In VS Code, use **Flutter: Change SDK** from the Command Palette and select
`C:\flutter` if the Dart analyzer does not automatically find the SDK.

## API base URL configuration

The API base URL is supplied at compile time with `API_BASE_URL`. It must point
to the `/api/v1` prefix and contains no credentials.

- Android emulator: the default is `http://127.0.0.1:5000/api/v1`, with
  `adb reverse tcp:5000 tcp:5000` forwarding to the Docker host. Debug builds
  permit cleartext HTTP for this local connection; release builds should use
  HTTPS.
- Physical device: use the development computer's host-reachable LAN address.
- Production: supply the deployed HTTPS API URL.

For example, on a physical device:

```powershell
flutter run -d DEVICE_ID --dart-define="API_BASE_URL=http://192.168.1.25:5000/api/v1"
```

Replace `DEVICE_ID` with the ID from `adb devices` and the example LAN address
with the development computer's actual address. Do not put JWTs, Stripe
secrets, or other credentials in `--dart-define`.

## Validation

```powershell
dart format --set-exit-if-changed lib test
flutter analyze
flutter test
```

These checks do not install or launch the app. Build a platform package only
when you specifically need one for manual device testing.
