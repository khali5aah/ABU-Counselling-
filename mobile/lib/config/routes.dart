import 'package:flutter/material.dart';

import '../core/secuirity/local_auth_gate.dart';
import '../features/auth/screens/account_setup_screen.dart';
import '../features/auth/screens/login_screen.dart';
import '../features/auth/screens/otp_screen.dart';
import '../features/auth/screens/phone_entry_screen.dart';
import '../features/auth/screens/welcome_screen.dart';
import '../features/cases/models/case_model.dart';
import '../features/cases/screens/case_chat_screen.dart';
import '../features/cases/screens/case_details_screen.dart';
import '../features/cases/screens/create_case_screen.dart';
import '../features/home/home_router.dart';

class Routes {
  static const splash = '/';
  static const welcome = '/welcome';
  static const phone = '/setup/phone';
  static const otp = '/setup/otp';
  static const setup = '/setup/account';
  static const login = '/login';
  static const home = '/home';
  static const casesCreate = '/cases/create';
  static const caseDetails = '/cases/details';
  static const chat = '/chat';

  static Route<dynamic> onGenerateRoute(RouteSettings settings) {
    switch (settings.name) {
      case welcome:
        return MaterialPageRoute(builder: (_) => const WelcomeScreen());
      case phone:
        return MaterialPageRoute(builder: (_) => const PhoneEntryScreen());
      case otp:
        final args = settings.arguments as OtpArgs;
        return MaterialPageRoute(builder: (_) => OtpScreen(args: args));
      case setup:
        final args = settings.arguments as SetupArgs;
        return MaterialPageRoute(builder: (_) => AccountSetupScreen(args: args));
      case login:
        return MaterialPageRoute(builder: (_) => const LoginScreen());
      case casesCreate:
        return MaterialPageRoute(
          builder: (_) => const CreateCaseScreen(),
        );
      case home:
        return MaterialPageRoute(builder: (_) => const HomeRouter());
      case caseDetails:
        final caseData = _normalizeCaseData(settings.arguments);
        return MaterialPageRoute(
          builder: (_) => LocalAuthenticationGate(
            localizedReason: 'Authenticate to view this counselling case',
            child: CaseDetailScreen(caseData: caseData),
          ),
        );
      case chat:
        final chatData = _normalizeCaseData(settings.arguments);
        return MaterialPageRoute(
          builder: (_) => LocalAuthenticationGate(
            localizedReason: 'Authenticate to open your counselling chat',
            child: CaseChatScreen(
              caseId: (chatData['id'] ?? 'general').toString(),
              pseudonym: (chatData['pseudonym'] ?? 'Protected Case').toString(),
              category: chatData['category']?.toString(),
              status: (chatData['status'] ?? 'Open').toString(),
            ),
          ),
        );
      default:
        return MaterialPageRoute(
          builder: (_) => Scaffold(
            body: Center(child: Text('No route defined for ${settings.name}')),
          ),
        );
    }
  }

  static Map<String, dynamic> _normalizeCaseData(Object? args) {
    if (args is CaseModel) {
      return <String, dynamic>{
        'id': args.id,
        'pseudonym': args.pseudonym,
        'category': args.category,
        'status': _formatCaseStatus(args.status),
        'created_at': _formatCaseDate(args.createdAt),
      };
    }
    if (args is Map) {
      final map = args.map((key, value) => MapEntry(key.toString(), value));
      if (!map.containsKey('created_at') && map['createdAt'] != null) {
        map['created_at'] = map['createdAt'].toString();
      }
      return map;
    }
    return <String, dynamic>{};
  }

  static String _formatCaseStatus(CaseStatus status) {
    switch (status) {
      case CaseStatus.open:
        return 'Open';
      case CaseStatus.inProgress:
        return 'In Progress';
      case CaseStatus.closed:
        return 'Closed';
    }
  }

  static String _formatCaseDate(DateTime dateTime) {
    final local = dateTime.toLocal();
    final y = local.year.toString().padLeft(4, '0');
    final m = local.month.toString().padLeft(2, '0');
    final d = local.day.toString().padLeft(2, '0');
    final hh = local.hour.toString().padLeft(2, '0');
    final mm = local.minute.toString().padLeft(2, '0');
    return '$y-$m-$d $hh:$mm';
  }
}

class OtpArgs {
  const OtpArgs({
    required this.phoneNumber,
    required this.requestId,
    required this.resendAfter,
    required this.message,
    this.isRegistrationCode = false,
  });

  final String phoneNumber;
  final String requestId;
  final int resendAfter;
  final String message;
  final bool isRegistrationCode;
}

class SetupArgs {
  const SetupArgs({
    required this.challengeId,
    required this.phoneNumber,
    required this.claimType,
    this.ecPhoneNumber,
  });
  final String challengeId;
  final String phoneNumber;
  final String claimType;
  final String? ecPhoneNumber;
}
