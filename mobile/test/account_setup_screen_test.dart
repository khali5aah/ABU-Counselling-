import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:chdc_counselling/config/env.dart';
import 'package:chdc_counselling/config/routes.dart';
import 'package:chdc_counselling/core/api/api_client.dart';
import 'package:chdc_counselling/core/api/mock_api_client.dart';
import 'package:chdc_counselling/core/storage/token_storage.dart';
import 'package:chdc_counselling/features/auth/auth_controller.dart';
import 'package:chdc_counselling/features/auth/screens/account_setup_screen.dart';

void main() {
  testWidgets(
    'mock account setup completes without device biometrics',
    (tester) async {
      final api = MockApiClient(InMemoryTokenStorage());
      final authController = AuthController(api);

      await tester.pumpWidget(
        MultiProvider(
          providers: [
            Provider<ApiClient>.value(value: api),
            ChangeNotifierProvider<AuthController>.value(
              value: authController,
            ),
          ],
          child: MaterialApp(
            home: const AccountSetupScreen(
              args: SetupArgs(
                challengeId: 'mock-challenge',
                phoneNumber: '+2348000000001',
                claimType: 'emergency_contact',
              ),
            ),
            routes: {
              Routes.home: (_) => const Scaffold(
                    body: Text('Mock setup complete'),
                  ),
            },
          ),
        ),
      );

      await tester.enterText(find.byType(TextField).at(0), 'amina_b');
      await tester.enterText(find.byType(TextField).at(1), 'S3cure!pass');
      await tester.enterText(find.byType(TextField).at(2), 'S3cure!pass');
      await tester.tap(find.text('Create account'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 650));
      await tester.pumpAndSettle();

      expect(find.text('Mock setup complete'), findsOneWidget);
    },
    skip: !Env.useMock,
  );

  testWidgets(
    'existing emergency contact links a claim without creating an account',
    (tester) async {
      final api = MockApiClient(InMemoryTokenStorage());
      final authController = AuthController(api)
        ..setAccountType('emergency_contact');

      await tester.pumpWidget(
        MultiProvider(
          providers: [
            Provider<ApiClient>.value(value: api),
            ChangeNotifierProvider<AuthController>.value(
              value: authController,
            ),
          ],
          child: MaterialApp(
            home: const AccountSetupScreen(
              args: SetupArgs(
                challengeId: 'mock-challenge',
                phoneNumber: '+2348000000002',
                claimType: 'emergency_contact',
              ),
            ),
            routes: {
              Routes.home: (_) => const Scaffold(
                    body: Text('Existing contact linked'),
                  ),
            },
          ),
        ),
      );

      expect(find.byType(TextField), findsNothing);
      await tester.tap(find.text('Link claim'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 650));
      await tester.pumpAndSettle();

      expect(find.text('Existing contact linked'), findsOneWidget);
    },
    skip: !Env.useMock,
  );
}
