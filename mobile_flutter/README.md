# Flutter mobile research client
This is **client source**, not a fully generated Flutter platform project or shipped mobile app.
Install Flutter, run `flutter create pulselab_mobile`, copy this folder's `pubspec.yaml` and `lib/main.dart`, then `flutter pub get`.
On an Android emulator run: `flutter run --dart-define=API_URL=http://10.0.2.2:8000`.
Local HTTP is for emulators only; production requires HTTPS, secure token storage, certificate verification, and platform privacy configuration.
The client can sign in and display patient observations. Push notifications, registration, camera-based measurements, and biometric login are **future work**.
