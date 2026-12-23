import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:chdc_counselling/core/api/api_client.dart';
import 'package:chdc_counselling/core/api/mock_api_client.dart';
import 'package:chdc_counselling/core/storage/token_storage.dart';
import 'package:chdc_counselling/features/auth/auth_controller.dart';
import 'package:chdc_counselling/features/cases/case_controller.dart';
import 'package:chdc_counselling/features/emergency_contact/emergency_contact_home.dart';
import 'package:chdc_counselling/features/home/home_router.dart';
import 'package:chdc_counselling/features/navigation/main_tab_screen.dart';

void main() {
  testWidgets('student routing opens the cases, approvals, and profile tabs',
      (tester) async {
    final api = MockApiClient(InMemoryTokenStorage());
    final authController = AuthController()..setAccountType('student');
    final caseController = CaseController(api: api);

    await tester.pumpWidget(
      MultiProvider(
        providers: [
          Provider<ApiClient>.value(value: api),
          ChangeNotifierProvider<AuthController>.value(
            value: authController,
          ),
          ChangeNotifierProvider<CaseController>.value(
            value: caseController,
          ),
        ],
        child: const MaterialApp(home: HomeRouter()),
      ),
    );

    expect(find.byType(MainTabScreen), findsOneWidget);
    expect(find.text('Cases'), findsOneWidget);
    expect(find.text('Approvals'), findsOneWidget);
    expect(find.text('Profile'), findsOneWidget);
  });

  testWidgets('emergency contact routing shows the placeholder page',
      (tester) async {
    final authController = AuthController()
      ..setAccountType('emergency_contact');

    await tester.pumpWidget(
      ChangeNotifierProvider<AuthController>.value(
        value: authController,
        child: const MaterialApp(home: HomeRouter()),
      ),
    );

    expect(find.byType(EmergencyContactHome), findsOneWidget);
    expect(
        find.text('You are logged in as emergency contact.'), findsOneWidget);
    expect(find.text('Cases'), findsNothing);
  });
}
