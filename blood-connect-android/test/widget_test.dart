import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:blood/screens/login_screen.dart';

void main() {
  Future<void> showLogin(WidgetTester tester) async {
    tester.view.physicalSize = const Size(390, 1000);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(const MaterialApp(home: LoginScreen()));
    await tester.pumpAndSettle();
  }

  testWidgets('Login displays credentials without a server URL field', (tester) async {
    await showLogin(tester);
    expect(find.text('Sign in to continue'), findsOneWidget);
    expect(find.byType(TextFormField), findsNWidgets(2));
    expect(find.text('Email Address'), findsOneWidget);
    expect(find.text('Password'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('Empty login is rejected before contacting Firebase', (tester) async {
    await showLogin(tester);
    await tester.ensureVisible(find.text('LOGIN'));
    await tester.tap(find.text('LOGIN'));
    await tester.pump();
    expect(find.text('Please enter email and password'), findsOneWidget);
  });

  testWidgets('Password visibility can be toggled', (tester) async {
    await showLogin(tester);
    expect(tester.widget<TextField>(find.byType(TextField).last).obscureText, isTrue);
    await tester.tap(find.byIcon(Icons.visibility_off));
    await tester.pump();
    expect(tester.widget<TextField>(find.byType(TextField).last).obscureText, isFalse);
  });
}
