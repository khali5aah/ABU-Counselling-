import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/api/api_client.dart';
import '../../core/api/api_exception.dart';
import '../../core/storage/protected_number_storage.dart';

class StudentHome extends StatefulWidget {
  const StudentHome({super.key});

  @override
  State<StudentHome> createState() => _StudentHomeState();
}

class _StudentHomeState extends State<StudentHome> {
  String _status = '';

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_loadStatus);
  }

  Future<void> _loadStatus() async {
    try {
      final api = context.read<ApiClient>();
      final result = await api.ecStatus();
      if (!mounted) return;
      if (result.status == 'setup_failed') {
        await ProtectedNumberStorage().discardContactNumber();
        if (!mounted) return;
        await api.ackEcStatus();
      }
      if (mounted) setState(() => _status = result.status);
    } on ApiException {
      if (mounted) setState(() => _status = 'none');
    }
  }

  @override
  Widget build(BuildContext context) {
    final statusText = switch (_status) {
      'setup_failed' =>
        'Your emergency contact was not set up. You can arrange it again at the office.',
      'pending' => 'Waiting for your emergency contact.',
      'linked' => 'Emergency contact linked.',
      _ => '',
    };
    return Scaffold(
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Text('Student home'),
              if (statusText.isNotEmpty) ...[
                const SizedBox(height: 16),
                Text(statusText, textAlign: TextAlign.center),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

