import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../config/routes.dart';
import '../../../core/secuirity/local_auth_gate.dart';
import '../case_controller.dart';

class CasesScreen extends StatelessWidget {
  const CasesScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final cases = context.watch<CaseController>().cases;

    return LocalAuthenticationGate(
      localizedReason: 'Authenticate to access private counselling cases',
      child: Scaffold(
        appBar: AppBar(title: const Text('My Cases')),
        floatingActionButton: FloatingActionButton(
          onPressed: () {
            Navigator.pushNamed(context, Routes.casesCreate);
          },
          child: const Icon(Icons.add),
        ),
        body: cases.isEmpty
            ? const Center(child: Text('No active cases found.'))
            : ListView.builder(
                itemCount: cases.length,
                itemBuilder: (context, index) {
                  final item = cases[index];
                  return ListTile(
                    title: Text(item.pseudonym),
                    subtitle: const Text('Tap to authenticate and view details'),
                    trailing: Chip(
                      label: Text(item.status.name.toUpperCase()),
                    ),
                    onTap: () {
                      Navigator.pushNamed(
                        context,
                        Routes.caseDetails,
                        arguments: item,
                      );
                    },
                  );
                },
              ),
      ),
    );
  }
}