import 'package:chdc_counselling/config/routes.dart';
import 'package:chdc_counselling/core/api/mock_api_client.dart';
import 'package:chdc_counselling/core/secuirity/biometric_service.dart';
import 'package:chdc_counselling/core/secuirity/local_auth_gate.dart';
import 'package:chdc_counselling/core/storage/protected_number_storage.dart';
import 'package:chdc_counselling/core/storage/token_storage.dart';
import 'package:chdc_counselling/features/cases/case_controller.dart';
import 'package:chdc_counselling/features/cases/cases_list_screen.dart';
import 'package:chdc_counselling/features/cases/models/case_model.dart';
import 'package:chdc_counselling/features/cases/screens/case_chat_screen.dart';
import 'package:chdc_counselling/features/cases/screens/case_details_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:local_auth/local_auth.dart';
import 'package:provider/provider.dart';

class _AllowAllAuthClient implements LocalAuthenticationClient {
  @override
  Future<bool> get canCheckBiometrics async => false;

  @override
  Future<List<BiometricType>> getAvailableBiometrics() async => const [];

  @override
  Future<bool> isDeviceSupported() async => true;

  @override
  Future<bool> authenticate({
    required String localizedReason,
    required bool biometricOnly,
    required bool stickyAuth,
  }) async =>
      true;
}

class _ThrowingAuthClient implements LocalAuthenticationClient {
  @override
  Future<bool> get canCheckBiometrics =>
      Future.error(MissingPluginException('no plugin'));

  @override
  Future<List<BiometricType>> getAvailableBiometrics() =>
      Future.error(MissingPluginException('no plugin'));

  @override
  Future<bool> isDeviceSupported() =>
      Future.error(MissingPluginException('no plugin'));

  @override
  Future<bool> authenticate({
    required String localizedReason,
    required bool biometricOnly,
    required bool stickyAuth,
  }) =>
      Future.error(MissingPluginException('no plugin'));
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() {
    FlutterSecureStorage.setMockInitialValues({});
  });

  testWidgets(
      'creates encrypted case, opens details, and sends PII-scrubbed real chat messages',
      (tester) async {
    final caseStorage = InMemoryCaseStorage();
    final chatStorage = InMemoryChatStorage();
    final api = MockApiClient(InMemoryTokenStorage());
    final caseController = CaseController(
      api: api,
      storage: caseStorage,
      chatStorage: chatStorage,
    );
    final biometricService = BiometricService(auth: _AllowAllAuthClient());
    await ProtectedNumberStorage().saveStudentNumbers(
      ownNumber: '08031234567',
      contactNumber: null,
    );

    await tester.pumpWidget(
      ChangeNotifierProvider<CaseController>.value(
        value: caseController,
        child: MaterialApp(
          home: const CasesListScreen(),
          onGenerateRoute: (settings) {
            final generated =
                Routes.onGenerateRoute(settings) as MaterialPageRoute<dynamic>;
            if (settings.name == Routes.caseDetails ||
                settings.name == Routes.chat) {
              return MaterialPageRoute<void>(
                settings: settings,
                builder: (context) {
                  final gate = generated.builder(context);
                  if (gate is LocalAuthenticationGate) {
                    return LocalAuthenticationGate(
                      localizedReason: gate.localizedReason,
                      biometricService: biometricService,
                      child: gate.child,
                    );
                  }
                  return gate;
                },
              );
            }
            return generated;
          },
        ),
      ),
    );

    expect(find.text('No cases found'), findsOneWidget);

    await tester.tap(find.text('Add Your First Case'));
    await tester.pumpAndSettle();

    expect(find.text('New Counselling Request'), findsOneWidget);
    expect(find.text('Enrolled Phone Number'), findsNothing);
    expect(find.text('Registration Matric Number (prototype)'), findsNothing);

    final fields = find.byType(TextFormField);
    expect(fields, findsOneWidget);

    await tester.tap(find.text('Academic Stress'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Mental Health').last);
    await tester.pumpAndSettle();

    const rawDescription =
        'Call 08031234567 at Room 204B, feeling overwhelmed.';
    await tester.enterText(fields.at(0), rawDescription);
    await tester.tap(find.text('Submit Request'));
    await tester.pump();
    for (var i = 0; i < 80 && caseController.cases.isEmpty; i++) {
      await tester.runAsync(
        () => Future<void>.delayed(const Duration(milliseconds: 50)),
      );
      await tester.pump();
    }
    await tester.pumpAndSettle();

    expect(find.text('Prototype Crypto Summary'), findsNothing);

    expect(caseController.cases, hasLength(1));
    final created = caseController.cases.first;
    expect(created.category, 'Mental Health');
    expect(created.status, CaseStatus.open);
    expect(created.description, isNot(contains('08031234567')));
    expect(created.description, contains('[PHONE]'));
    expect(created.description, contains('[LOCATION]'));

    expect(find.text('Case submitted as ${created.pseudonym}'), findsOneWidget);
    expect(find.text(created.pseudonym), findsOneWidget);
    expect(find.text(rawDescription), findsNothing);

    // Navigate to Case Details.
    await tester.tap(find.text(created.pseudonym));
    await tester.pumpAndSettle();

    expect(find.byType(CaseDetailScreen), findsOneWidget);
    expect(find.text('Case: ${created.pseudonym}'), findsOneWidget);
    expect(find.text('Open'), findsOneWidget);
    expect(find.text('Category: Mental Health'), findsOneWidget);

    // Open real Counselor Chat (not dummy chat).
    await tester.tap(find.text('Open Counselor Chat'));
    await tester.pumpAndSettle();

    expect(find.byType(CaseChatScreen), findsOneWidget);
    expect(find.text('Chat: ${created.pseudonym}'), findsOneWidget);
    expect(
      find.textContaining('Your case is pseudonymous and private'),
      findsOneWidget,
    );

    // Send a real message with accidental PII and confirm it gets scrubbed & shown.
    await tester.enterText(
      find.byType(TextField),
      'Reach me at student@abu.edu.ng please.',
    );
    await tester.tap(find.byIcon(Icons.send));
    await tester.pump();
    for (var i = 0;
        i < 40 && find.text('Reach me at [EMAIL] please.').evaluate().isEmpty;
        i++) {
      await tester.runAsync(
        () => Future<void>.delayed(const Duration(milliseconds: 50)),
      );
      await tester.pump();
    }
    await tester.pumpAndSettle();

    expect(find.text('Reach me at [EMAIL] please.'), findsOneWidget);
    expect(find.textContaining('student@abu.edu.ng'), findsNothing);
  });

  test('CaseController persists cases and chat messages across instances',
      () async {
    final caseStorage = InMemoryCaseStorage();
    final chatStorage = InMemoryChatStorage();
    final first =
        CaseController(storage: caseStorage, chatStorage: chatStorage);

    await first.createCase(
      phoneNumber: '08031234567',
      category: 'Career Advice',
      description: 'Need guidance on internship applications.',
    );
    final createdId = first.cases.first.id;
    await first.sendMessage(
      caseId: createdId,
      body: 'Hello counselor, call 08031234567.',
    );

    final second =
        CaseController(storage: caseStorage, chatStorage: chatStorage);
    await second.loadCases();
    await second.loadMessages(createdId);

    expect(second.cases, hasLength(1));
    expect(second.cases.first.id, createdId);
    expect(
      second.messagesFor(createdId).any((m) => m.body.contains('[PHONE]')),
      isTrue,
    );
  });

  test('BiometricService catches MissingPluginException cleanly', () async {
    final service = BiometricService(auth: _ThrowingAuthClient());
    expect(await service.isBiometricsAvailable(), isFalse);
    expect(await service.authenticate(localizedReason: 'Test'), isFalse);
  });
}
