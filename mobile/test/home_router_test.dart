import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:chdc_counselling/config/env.dart';
import 'package:chdc_counselling/core/api/api_client.dart';
import 'package:chdc_counselling/core/api/mock_api_client.dart';
import 'package:chdc_counselling/core/storage/token_storage.dart';
import 'package:chdc_counselling/features/auth/auth_controller.dart';
import 'package:chdc_counselling/features/home/home_router.dart';
import 'package:chdc_counselling/features/student/student_home.dart';

void main() {
  testWidgets('mock student routing uses the P3 student home', (tester) async {
    final api = MockApiClient(InMemoryTokenStorage());
    final authController = AuthController()..setAccountType('student');

    await tester.pumpWidget(
      MultiProvider(
        providers: [
          Provider<ApiClient>.value(value: api),
          ChangeNotifierProvider<AuthController>.value(
            value: authController,
          ),
        ],
        child: const MaterialApp(home: HomeRouter()),
      ),
    );

    expect(find.byType(StudentHome), findsOneWidget);
    expect(find.text('Pink Flame'), findsNothing);

    await tester.pump(const Duration(milliseconds: 650));
    expect(find.text('Waiting for your emergency contact.'), findsOneWidget);
  }, skip: !Env.useMock);
}
