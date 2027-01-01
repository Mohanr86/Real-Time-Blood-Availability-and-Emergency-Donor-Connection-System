import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/foundation.dart';

class DefaultFirebaseOptions {
  static FirebaseOptions get currentPlatform {
    if (!kIsWeb && defaultTargetPlatform == TargetPlatform.android) {
      return android;
    }
    throw UnsupportedError('Configure Firebase for this platform first.');
  }

  static const FirebaseOptions android = FirebaseOptions(
    apiKey: "AIzaSyDxEaUHaFBy_6xXg2-sIT3G6K2CCPREGrA",
    appId: "1:110913001600:android:25abe1be17c6ab863b6e65",
    messagingSenderId: "110913001600",
    projectId: "blood-connect-c821e",
    storageBucket: "blood-connect-c821e.firebasestorage.app",
  );
}
