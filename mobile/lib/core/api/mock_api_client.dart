import 'dart:async';

import '../models/auth_session.dart';
import '../models/case_message.dart';
import '../models/otp_results.dart';
import '../models/user.dart';
import '../storage/token_storage.dart';
import '../models/m3_claim_models.dart';
import 'api_client.dart';
import 'api_exception.dart';

class MockApiClient implements ApiClient {
  MockApiClient(this._storage);

  final TokenStorage _storage;
  final List<Map<String, dynamic>> _mockCases = [];
  final Map<String, List<CaseMessage>> _mockMessages = {};
  int _messageSeq = 0;
  String _mockUsername = 'student1';

  static const _mockAccess = 'mock-access-token';
  static const _mockRefresh = 'mock-refresh-token';
  static const _registeredTestPhone = '+2348000000001';
  static const _genericOtpMessage =
      'If this number is registered and not yet set up, a verification code has been sent by SMS.';
  bool _hasVerifiedSetupToken = false;

  Future<void> _delay() => Future<void>.delayed(
        const Duration(milliseconds: 600),
      );

  @override
  Future<ClaimStartResult> startClaim(String phoneNumber) async {
    await _delay();
    if (phoneNumber == '+2348000000007') {
      throw const ApiException(
        statusCode: 404,
        code: 'no_registration',
        message:
            'No registration found for this number. Please visit the counseling office.',
      );
    }
    if (phoneNumber == '+2348000000009') {
      throw const ApiException(
        statusCode: 429,
        code: 'rate_limited',
        message: 'Too many requests. Please wait and try again.',
      );
    }
    return const ClaimStartResult(
      challengeId: '00000000-0000-4000-8000-000000000002',
    );
  }

  @override
  Future<ClaimConfirmResult> confirmClaim({
    required String challengeId,
    required String code,
  }) async {
    await _delay();
    if (code == '123456') {
      return const ClaimConfirmResult(
        claimType: 'registration',
        ecPhoneNumber: '+2348000000002',
      );
    }
    if (code == '999999') {
      throw const ApiException(
        statusCode: 423,
        code: 'challenge_blocked',
        message: 'Too many incorrect attempts. Request a new code.',
      );
    }
    throw const ApiException(
      statusCode: 400,
      code: 'invalid_code',
      message: 'The code is incorrect.',
    );
  }

  @override
  Future<void> activateClaim({
    required String challengeId,
    required String username,
    required String password,
    String? claimType,
    String? sharePublicKey,
  }) async {
    await _delay();
    if (username.trim().toLowerCase() == 'taken_user') {
      throw const ApiException(
        statusCode: 409,
        code: 'username_taken',
        message: 'This username is already taken.',
      );
    }
    _mockUsername = username.trim().toLowerCase();
    await _storage.save(access: _mockAccess, refresh: _mockRefresh);
  }

  @override
  Future<void> linkExistingClaim(String challengeId) async {
    await _delay();
  }

  @override
  Future<M3LoginResult> loginM3({
    required String username,
    required String password,
  }) async {
    await _delay();
    final normalizedUsername = username.trim().toLowerCase();
    final accountType = switch (normalizedUsername) {
      'student1' => 'student',
      'emergency1' => 'emergency_contact',
      _ => null,
    };
    if (accountType == null || password != 'Password123!') {
      throw const ApiException(
        statusCode: 401,
        code: 'invalid_credentials',
        message: 'Incorrect username or password.',
      );
    }
    _mockUsername = normalizedUsername;
    await _storage.save(access: _mockAccess, refresh: _mockRefresh);
    return M3LoginResult(
      accessToken: _mockAccess,
      accountType: accountType,
      accountExpiryDate: '2027-12-31',
    );
  }

  @override
  Future<EcStatusResult> ecStatus() async {
    await _delay();
    return const EcStatusResult(status: 'pending');
  }

  @override
  Future<void> ackEcStatus() async {
    await _delay();
  }

  @override
  Future<OtpRequestResult> requestOtp(String phoneNumber) async {
    await _delay();
    if (phoneNumber == '+2348000000008') {
      throw const ApiException(
        statusCode: 429,
        code: 'rate_limited',
        message: 'Too many requests. Please wait and try again.',
        retryAfter: 42,
      );
    }
    return const OtpRequestResult(
      requestId: '00000000-0000-4000-8000-000000000001',
      message: _genericOtpMessage,
      expiresIn: 300,
      resendAfter: 60,
    );
  }

  @override
  Future<OtpVerifyResult> verifyOtp({
    required String phoneNumber,
    required String requestId,
    required String code,
  }) async {
    await _delay();
    if (phoneNumber != _registeredTestPhone) {
      throw const ApiException(
        statusCode: 400,
        code: 'invalid_otp',
        message: 'The code is incorrect.',
      );
    }
    if (code == '123456') {
      _hasVerifiedSetupToken = true;
      return const OtpVerifyResult(
        setupToken: 'mock-setup-token',
        expiresIn: 600,
      );
    }
    if (code == '000000') {
      throw const ApiException(
        statusCode: 400,
        code: 'otp_expired',
        message: 'This code has expired. Request a new one.',
      );
    }
    if (code == '999999') {
      throw const ApiException(
        statusCode: 400,
        code: 'otp_attempts_exceeded',
        message: 'Too many incorrect attempts. Request a new code.',
      );
    }
    throw const ApiException(
      statusCode: 400,
      code: 'invalid_otp',
      message: 'The code is incorrect.',
      attemptsRemaining: 4,
    );
  }

  @override
  Future<AuthSession> setupAccount({
    required String setupToken,
    required String username,
    required String password,
  }) async {
    await _delay();
    if (setupToken != 'mock-setup-token' || !_hasVerifiedSetupToken) {
      throw const ApiException(
        statusCode: 400,
        code: 'setup_token_invalid',
        message:
            'Your verification has expired. Please verify your phone number again.',
      );
    }
    if (username.toLowerCase() == 'taken_user') {
      throw const ApiException(
        statusCode: 409,
        code: 'duplicate',
        message: 'Some details are already registered.',
        fields: {
          'username': ['This username is taken.'],
        },
      );
    }
    final session = AuthSession(
      access: _mockAccess,
      refresh: _mockRefresh,
      user: _mockUser(username: username.trim().toLowerCase()),
    );
    _mockUsername = username.trim().toLowerCase();
    await _storage.save(access: session.access, refresh: session.refresh);
    _hasVerifiedSetupToken = false;
    return session;
  }

  @override
  Future<AuthSession> login({
    required String username,
    required String password,
  }) async {
    await _delay();
    if (username.trim().toLowerCase() != 'student1' ||
        password != 'Password123!') {
      throw const ApiException(
        statusCode: 401,
        code: 'invalid_credentials',
        message: 'Incorrect username or password.',
      );
    }
    final session = AuthSession(
      access: _mockAccess,
      refresh: _mockRefresh,
      user: User(
        id: '00000000-0000-4000-8000-0000000000aa',
        username: 'student1',
        phoneNumber: '+2348000000001',
        dateJoined: DateTime.utc(2026, 10, 21, 9),
      ),
    );
    _mockUsername = 'student1';
    await _storage.save(access: session.access, refresh: session.refresh);
    return session;
  }

  @override
  Future<User> me() async {
    await _delay();
    if (await _storage.readAccess() != _mockAccess) {
      if (await _storage.readRefresh() != _mockRefresh) {
        await _storage.clear();
        throw const ApiException(
          statusCode: 401,
          code: 'token_invalid',
          message: 'Your session has expired. Please log in again.',
        );
      }
      await _storage.save(access: _mockAccess, refresh: _mockRefresh);
    }
    return _mockUser(username: _mockUsername);
  }

  @override
  Future<void> logout() async {
    await _delay();
    await _storage.clear();
  }

  @override
  Future<bool> hasSession() async {
    await _delay();
    return await _storage.readAccess() != null;
  }

  @override
  Future<List<Map<String, dynamic>>> listCases() async =>
      List<Map<String, dynamic>>.from(_mockCases);

  @override
  Future<Map<String, dynamic>> createCaseRemote(
    Map<String, dynamic> payload,
  ) async {
    final stored = <String, dynamic>{
      ...payload,
      'status': payload['status'] ?? 'open',
      'created_at':
          payload['created_at'] ?? DateTime.now().toUtc().toIso8601String(),
    };
    _mockCases.insert(0, stored);
    return stored;
  }

  @override
  Future<List<CaseMessage>> listCaseMessages(String caseId) async {
    final existing = _mockMessages[caseId];
    if (existing != null) return List<CaseMessage>.from(existing);
    final welcome = CaseMessage(
      id: 'msg-${++_messageSeq}',
      caseId: caseId,
      senderRole: 'counselor',
      body:
          'Welcome to CHDC E-Counselling. Your case is pseudonymous and private—how can we support you right now?',
      createdAt: DateTime.now(),
    );
    _mockMessages[caseId] = [welcome];
    return [welcome];
  }

  @override
  Future<CaseMessage> sendCaseMessage({
    required String caseId,
    required String body,
  }) async {
    final list = _mockMessages.putIfAbsent(caseId, () => []);
    final studentMessage = CaseMessage(
      id: 'msg-${++_messageSeq}',
      caseId: caseId,
      senderRole: 'student',
      body: body,
      createdAt: DateTime.now(),
    );
    list.add(studentMessage);
    return studentMessage;
  }

  User _mockUser({required String username}) => User(
        id: '00000000-0000-4000-8000-0000000000aa',
        username: username,
        phoneNumber: '+2348000000001',
        dateJoined: DateTime.utc(2026, 10, 21, 9),
      );
}
