import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../config/routes.dart';
import 'case_controller.dart';
import 'models/case_model.dart';

class CasesListScreen extends StatefulWidget {
  const CasesListScreen({super.key});

  @override
  State<CasesListScreen> createState() => _CasesListScreenState();
}

class _CasesListScreenState extends State<CasesListScreen> {
  Future<void> _openCreateCase() async {
    final created = await Navigator.pushNamed<dynamic>(
      context,
      Routes.casesCreate,
    );
    if (!mounted || created != true) return;
    final cases = context.read<CaseController>().cases;
    final pseudonym = cases.isNotEmpty ? cases.first.pseudonym : null;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          pseudonym != null
              ? 'Case submitted as $pseudonym'
              : 'Counselling request submitted',
        ),
      ),
    );
  }

  void _openCaseDetails(CaseModel caseItem) {
    ScaffoldMessenger.of(context).hideCurrentSnackBar();
    Navigator.pushNamed(
      context,
      Routes.caseDetails,
      arguments: caseItem,
    );
  }

  @override
  Widget build(BuildContext context) {
    final caseController = context.watch<CaseController>();
    final casesList = caseController.cases;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Your Cases'),
      ),
      body: casesList.isEmpty
          ? Center(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const Text('No cases found'),
                  const SizedBox(height: 16),
                  ElevatedButton.icon(
                    onPressed: _openCreateCase,
                    icon: const Icon(Icons.add),
                    label: const Text('Add Your First Case'),
                  ),
                ],
              ),
            )
          : ListView.builder(
              itemCount: casesList.length,
              itemBuilder: (context, index) {
                final caseItem = casesList[index];
                final pseudonym = caseItem.pseudonym.isNotEmpty
                    ? caseItem.pseudonym
                    : 'Protected Case';
                return Card(
                  margin:
                      const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                  child: ListTile(
                    leading: const CircleAvatar(
                      child: Icon(Icons.folder_open),
                    ),
                    title: Text(
                      pseudonym,
                      style: const TextStyle(fontWeight: FontWeight.bold),
                    ),
                    subtitle:
                        const Text('Tap to authenticate and view details'),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => _openCaseDetails(caseItem),
                  ),
                );
              },
            ),
      floatingActionButton: FloatingActionButton(
        onPressed: _openCreateCase,
        child: const Icon(Icons.add),
      ),
    );
  }
}
