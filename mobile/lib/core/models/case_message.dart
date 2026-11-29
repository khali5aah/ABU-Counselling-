class CaseMessage {
  const CaseMessage({
    required this.id,
    required this.caseId,
    required this.senderRole,
    required this.body,
    required this.createdAt,
  });

  final String id;
  final String caseId;
  final String senderRole; // 'student' or 'counselor'
  final String body;
  final DateTime createdAt;

  bool get isStudent => senderRole == 'student';

  Map<String, dynamic> toJson() => {
        'id': id,
        'case_id': caseId,
        'sender_role': senderRole,
        'body': body,
        'created_at': createdAt.toIso8601String(),
      };

  factory CaseMessage.fromJson(Map<String, dynamic> json) => CaseMessage(
        id: json['id'].toString(),
        caseId: (json['case_id'] ?? '').toString(),
        senderRole: (json['sender_role'] ?? 'student').toString(),
        body: (json['body'] ?? '').toString(),
        createdAt: DateTime.parse(json['created_at'].toString()),
      );
}
