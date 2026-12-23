import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:chdc_counselling/config/routes.dart';
import 'package:chdc_counselling/core/api/api_client.dart';
import 'package:chdc_counselling/core/api/mock_api_client.dart';
import 'package:chdc_counselling/core/storage/token_storage.dart';
import 'package:chdc_counselling/features/auth/auth_controller.dart';
import 'package:chdc_counselling/features/cases/case_controller.dart';
import 'package:chdc_counselling/features/emergency_contact/emergency_contact_home.dart';
import 'package:chdc_counselling/features/navigation/main_tab_screen.dart';

void main() {
  late MockApiClient api;
  late InMemoryTokenStorage tokenStorage;
  late AuthController authController;
  late CaseController caseController;

  Future<void> pumpLoginScreen(WidgetTester tester) async {
    await tester.pumpWidget(
      MultiProvider(
        providers: [
          Provider<ApiClient>.value(value: api),
          ChangeNotifierProvider<AuthController>.value(value: authController),
          ChangeNotifierProvider<CaseController>.value(value: caseController),
        ],
        child: MaterialApp(
          initialRoute: Routes.login,
          onGenerateRoute: Routes.onGenerateRoute,
        ),
      ),
    );
  }

  setUp(() {
    tokenStorage = InMemoryTokenStorage();
    api = MockApiClient(tokenStorage);
    authController = AuthController(api);
    caseController = CaseController(
      api: api,
      storage: InMemoryCaseStorage(),
      chatStorage: InMemoryChatStorage(),
    );
  });

  testWidgets('student login opens the existing student tabs', (tester) async {
    await pumpLoginScreen(tester);

    expect(find.text('Login as Student'), findsOneWidget);
    expect(find.text('Login as Emergency Contact'), findsOneWidget);
    await tester.tap(find.text('Login as Student'));
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField).at(0), 'student1');
    await tester.enterText(find.byType(TextField).at(1), 'Password123!');
    await tester.tap(find.widgetWithText(FilledButton, 'Sign In'));
    await tester.pumpAndSettle(const Duration(seconds: 2));

    expect(find.byType(MainTabScreen), findsOneWidget);
    expect(find.text('Your Cases'), findsOneWidget);
    expect(find.text('Approvals'), findsOneWidget);
    expect(authController.accountType, 'student');
  });

  testWidgets('emergency contact login opens the placeholder page',
      (tester) async {
    await pumpLoginScreen(tester);
    await tester.tap(find.text('Login as Emergency Contact'));
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField).at(0), 'emergency1');
    await tester.enterText(find.byType(TextField).at(1), 'Password123!');
    await tester.tap(find.widgetWithText(FilledButton, 'Sign In'));
    await tester.pumpAndSettle(const Duration(seconds: 2));

    expect(find.byType(EmergencyContactHome), findsOneWidget);
    expect(
        find.text('You are logged in as emergency contact.'), findsOneWidget);
    expect(authController.accountType, 'emergency_contact');
  });

  testWidgets('login rejects credentials belonging to the other account type',
      (tester) async {
    await pumpLoginScreen(tester);
    await tester.tap(find.text('Login as Emergency Contact'));
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField).at(0), 'student1');
    await tester.enterText(find.byType(TextField).at(1), 'Password123!');
    await tester.tap(find.widgetWithText(FilledButton, 'Sign In'));
    await tester.pumpAndSettle(const Duration(seconds: 2));

    expect(
        find.textContaining('This account is for a student'), findsOneWidget);
    expect(find.byType(EmergencyContactHome), findsNothing);
    expect(await tokenStorage.readAccess(), isNull);
  });
}
