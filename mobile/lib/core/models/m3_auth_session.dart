class M3AuthSession {
  const M3AuthSession({
    required this.accessToken,
    required this.accountType,
    required this.accountExpiryDate,
  });

  final String accessToken;
  final String accountType;
  final String? accountExpiryDate;

  factory M3AuthSession.fromJson(Map<String, dynamic> json) =>
      M3AuthSession(
        accessToken: json['access_token'] as String,
        accountType: json['account_type'] as String,
        accountExpiryDate: json['account_expiry_date'] as String?,
      );
}
