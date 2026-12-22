class ClaimStartResult {
  const ClaimStartResult({
    required this.challengeId,
    this.resendAfter = 60,
  });
  final String challengeId;
  final int resendAfter;
}

class ClaimConfirmResult {
  const ClaimConfirmResult({
    required this.claimType,
    required this.ecPhoneNumber,
  });
  final String claimType;
  final String? ecPhoneNumber;
}

class M3LoginResult {
  const M3LoginResult({
    required this.accessToken,
    required this.accountType,
    required this.accountExpiryDate,
  });
  final String accessToken;
  final String accountType;
  final String? accountExpiryDate;
}

class EcStatusResult {
  const EcStatusResult({required this.status});
  final String status;
}
