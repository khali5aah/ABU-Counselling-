import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'config/env.dart';
import 'config/routes.dart';
import 'core/api/api_client.dart';
import 'core/api/http_api_client.dart';
import 'core/api/mock_api_client.dart';
import 'core/storage/token_storage.dart';
import 'features/auth/auth_controller.dart';
import 'features/cases/case_controller.dart';

class ChdcApp extends StatelessWidget {
  const ChdcApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        Provider<ApiClient>(
          create: (_) {
            final tokenStorage = SecureTokenStorage();
            return Env.useMock
                ? MockApiClient(tokenStorage)
                : HttpApiClient(tokenStorage);
          },
        ),
        ChangeNotifierProxyProvider<ApiClient, AuthController>(
          create: (context) =>
              AuthController(context.read<ApiClient>())..bootstrap(),
          update: (context, api, previous) => previous ?? AuthController(api),
        ),
        ChangeNotifierProxyProvider<ApiClient, CaseController>(
          create: (context) =>
              CaseController(api: context.read<ApiClient>())..loadCases(),
          update: (context, api, previous) =>
              previous ?? CaseController(api: api),
        ),
      ],
      child: MaterialApp(
        title: 'CHDC E-Counselling',
        debugShowCheckedModeBanner: false,
        theme: ThemeData(
          useMaterial3: true,
          colorScheme: ColorScheme.fromSeed(
            seedColor: const Color(0xFF1E3A5F),
            error: const Color(0xFFFB3261),
          ),
        ),
        initialRoute: Routes.welcome,
        onGenerateRoute: Routes.onGenerateRoute,
        builder: (context, child) {
          if (Env.useMock && child != null) {
            return Directionality(
              textDirection: TextDirection.ltr,
              child: Banner(
                message: 'MOCK API',
                location: BannerLocation.topEnd,
                color: Colors.orange,
                child: child,
              ),
            );
          }
          return child ?? const SizedBox.shrink();
        },
      ),
    );
  }
}
