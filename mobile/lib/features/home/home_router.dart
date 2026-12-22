import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../features/auth/auth_controller.dart';
import '../../features/emergency_contact/emergency_contact_home.dart';
import '../../features/student/student_home.dart';

class HomeRouter extends StatelessWidget {
  const HomeRouter({super.key});

  @override
  Widget build(BuildContext context) {
    final accountType = context.watch<AuthController>().accountType;
    if (accountType == 'emergency_contact') {
      return const EmergencyContactHome();
    }
    return const StudentHome();
  }
}
