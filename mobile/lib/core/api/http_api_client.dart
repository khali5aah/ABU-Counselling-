import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:http/http.dart' as http;
import 'package:cryptography/cryptography.dart';

import '../../config/env.dart';
import '../models/auth_session.dart';
import '../models/case_message.dart';
import '../models/otp_results.dart';
import '../models/user.dart';
import '../storage/token_storage.dart';
import '../models/m3_claim_models.dart';
import '../secuirty/key_service.dart';
import 'api_client.dart';
import 'api_exception.dart';

class HttpApiClient implements ApiClient {
  HttpApiClient(
    this._storage, {
    http.Client? client,
    KeyService? keyService,
  })  : _client = client ?? http.Client(),
        _keyService = keyService ?? PlatformKeyService();

  final TokenStorage _storage;
  final http.Client _client;
  final KeyService _keyService;
  Future<void>? _refreshFuture;

  static const _headers = {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
    'ngrok-skip-browser-warning': 'true',
  };
  static const _sessionExpired = ApiException(
    statusCode: 401,
    code: 'token_invalid',
    message: 'Your session has expired. Please log in again.',
  );

  Future<dynamic> _requestJson(
    String method,
    String path, {
    Map<String, Object?>? body,
    String? accessToken,
  }) async {
    final headers = <String, String>{..._headers};
    if (accessToken != null) {
      headers['Authorization'] = 'Bearer $accessToken';
    }
    final request = http.Request(method, Uri.parse('${Env.baseUrl}$path'))
      ..headers.addAll(headers);
    if (body != null) request.body = jsonEncode(body);

    try {
      final streamed = await _client.send(request).timeout(
            const Duration(seconds: 15),
          );
      final response = await http.Response.fromStream(streamed).timeout(
        const Duration(seconds: 15),
      );
      if (response.statusCode < 200 || response.statusCode >= 300) {
        throw ApiException.fromResponse(response.statusCode, response.body);
      }
      if (response.statusCode == 204 || response.body.isEmpty) {
        return <String, dynamic>{};
      }
      return jsonDecode(response.body);
    } on ApiException {
      rethrow;
    } on SocketException {
      throw ApiException.networkError;
    } on TimeoutException {
      throw ApiException.networkError;
    } on http.ClientException {
      throw ApiException.networkError;
    } on HandshakeException {
      throw ApiException.networkError;
    }
  }

  Future<Map<String, dynamic>> _request(
    String method,
    String path, {
    Map<String, Object?>? body,
    String? accessToken,
  }) async {
    final decoded = await _requestJson(
      method,
      path,
      body: body,
      accessToken: accessToken,
    );
    if (decoded is! Map<String, dynamic>) {
      throw const ApiException(
        statusCode: 500,
        code: 'server_error',
        message: 'Something went wrong. Please try again.',
      );
    }
    return decoded;
  }

  String _hex(List<int> bytes) =>
      bytes.map((byte) => byte.toRadixString(16).padLeft(2, '0')).join();

  String _requestId() {
    final random = Random.secure();
    final bytes = List<int>.generate(16, (_) => random.nextInt(256));
    bytes[6] = (bytes[6] & 0x0f) | 0x40;
    bytes[8] = (bytes[8] & 0x3f) | 0x80;
    final hex = _hex(bytes);
    return '${hex.substring(0, 8)}-${hex.substring(8, 12)}-'
        '${hex.substring(12, 16)}-${hex.substring(16, 20)}-${hex.substring(20)}';
  }

  Future<Map<String, dynamic>> _signedRequest(
    String method,
    String path,
    Map<String, Object?> body,
    KeyService keyService, {
    String? bearer,
  }) async {
    final rawBody = body.isEmpty ? <int>[] : utf8.encode(jsonEncode(body));
    final hash = await Sha256().hash(rawBody);
    final requestTime =
        (DateTime.now().millisecondsSinceEpoch ~/ 1000).toString();
    final requestId = _requestId();
    final signedPath = path.startsWith('/api/v1/') ? path : '/api/v1$path';
    final signed = '$method\n$signedPath\n${_hex(hash.bytes)}\n'
        '$requestTime\n$requestId';
    final signature = await keyService.signWithDeviceKey(
      utf8.encode(signed),
    );
    final headers = <String, String>{..._headers};
    if (bearer != null) {
      headers['Authorization'] = 'Bearer $bearer';
    }
    headers['X-Request-Time'] = requestTime;
    headers['X-Request-Id'] = requestId;
    headers['X-Signature'] = base64Encode(signature);

    final request = http.Request(method, Uri.parse('${Env.baseUrl}$path'))
      ..headers.addAll(headers);
    if (body.isNotEmpty) {
      request.body = jsonEncode(body);
    }
    late final http.Response response;
    try {
      final streamed = await _client.send(request).timeout(
            const Duration(seconds: 15),
          );
      response = await http.Response.fromStream(streamed).timeout(
        const Duration(seconds: 15),
      );
    } on SocketException {
      throw ApiException.networkError;
    } on TimeoutException {
      throw ApiException.networkError;
    } on http.ClientException {
      throw ApiException.networkError;
    } on HandshakeException {
      throw ApiException.networkError;
    }
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw ApiException.fromResponse(response.statusCode, response.body);
    }
    if (response.statusCode == 204 || response.body.isEmpty) {
      return <String, dynamic>{};
    }
    final decoded = jsonDecode(response.body);
    if (decoded is! Map<String, dynamic>) {
      throw const ApiException(
        statusCode: 500,
        code: 'server_error',
        message: 'Something went wrong. Please try again.',
      );
    }
    return decoded;
  }

  Future<dynamic> _authenticatedRequest(
    String method,
    String path, {
    Map<String, Object?>? body,
  }) async {
    var access = await _storage.readAccess();
    try {
      return await _requestJson(
        method,
        path,
        body: body,
        accessToken: access ?? '',
      );
    } on ApiException catch (error) {
      if (error.statusCode != 401 ||
          (error.code != 'token_invalid' &&
              error.code != 'not_authenticated')) {
        rethrow;
      }
      await _refresh();
      access = await _storage.readAccess();
      return await _requestJson(
        method,
        path,
        body: body,
        accessToken: access ?? '',
      );
    }
  }

  @override
  Future<ClaimStartResult> startClaim(String phoneNumber) async {
    final decoded = await _request(
      'POST',
      '/claims/start/',
      body: {'phone_number': phoneNumber},
    );
    return ClaimStartResult(challengeId: decoded['challenge_id'] as String);
  }

  @override
  Future<ClaimConfirmResult> confirmClaim({
    required String challengeId,
    required String code,
  }) async {
    final decoded = await _request(
      'POST',
      '/claims/confirm/',
      body: {'challenge_id': challengeId, 'code': code},
    );
    return ClaimConfirmResult(
      claimType: decoded['claim_type'] as String,
      ecPhoneNumber: decoded['ec_phone_number'] as String?,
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
    final deviceKey = await _keyService.devicePublicKeyDer();
    final approvalKey = await _keyService.approvalPublicKeyDer();
    final body = <String, Object?>{
      'challenge_id': challengeId,
      'username': username.trim().toLowerCase(),
      'password': password,
      'device_key_public': deviceKey,
      'approval_key_public': approvalKey,
    };
    if (claimType == 'emergency_contact' && sharePublicKey != null) {
      body['share_public_key'] = sharePublicKey;
    }
    await _signedRequest(
      'POST',
      '/claims/activate/',
      body,
      _keyService,
    );
  }

  @override
  Future<void> linkExistingClaim(String challengeId) async {
    final access = await _storage.readAccess();
    if (access == null) {
      throw const ApiException(
        statusCode: 401,
        code: 'unauthorized',
        message: 'Please sign in again.',
      );
    }
    await _signedRequest(
      'POST',
      '/claims/link-existing/',
      {'challenge_id': challengeId},
      _keyService,
      bearer: access,
    );
  }

  @override
  Future<M3LoginResult> loginM3({
    required String username,
    required String password,
  }) async {
    final decoded = await _signedRequest(
      'POST',
      '/auth/login/',
      {'username': username.trim().toLowerCase(), 'password': password},
      _keyService,
    );
    final result = M3LoginResult(
      accessToken: decoded['access_token'] as String,
      accountType: decoded['account_type'] as String,
      accountExpiryDate: decoded['account_expiry_date'] as String?,
    );
    await _storage.save(access: result.accessToken, refresh: '');
    return result;
  }

  @override
  Future<EcStatusResult> ecStatus() async {
    final access = await _storage.readAccess();
    if (access == null) {
      throw const ApiException(
        statusCode: 401,
        code: 'unauthorized',
        message: 'Please sign in again.',
      );
    }
    final decoded = await _signedRequest(
      'GET',
      '/account/ec-status/',
      <String, Object?>{},
      _keyService,
      bearer: access,
    );
    return EcStatusResult(status: decoded['status'] as String);
  }

  @override
  Future<void> ackEcStatus() async {
    final access = await _storage.readAccess();
    if (access == null) {
      throw const ApiException(
        statusCode: 401,
        code: 'unauthorized',
        message: 'Please sign in again.',
      );
    }
    await _signedRequest(
      'POST',
      '/account/ec-status/ack/',
      <String, Object?>{},
      _keyService,
      bearer: access,
    );
  }

  @override
  Future<OtpRequestResult> requestOtp(String phoneNumber) async =>
      OtpRequestResult.fromJson(await _request(
        'POST',
        '/auth/otp/request/',
        body: {'phone_number': phoneNumber},
      ));

  @override
  Future<OtpVerifyResult> verifyOtp({
    required String phoneNumber,
    required String requestId,
    required String code,
  }) async =>
      OtpVerifyResult.fromJson(await _request(
        'POST',
        '/auth/otp/verify/',
        body: {
          'phone_number': phoneNumber,
          'request_id': requestId,
          'code': code,
        },
      ));

  @override
  Future<AuthSession> setupAccount({
    required String setupToken,
    required String username,
    required String password,
  }) async {
    final session = AuthSession.fromJson(await _request(
      'POST',
      '/auth/setup-account/',
      body: {
        'setup_token': setupToken,
        'username': username.trim().toLowerCase(),
        'password': password,
      },
    ));
    await _storage.save(access: session.access, refresh: session.refresh);
    return session;
  }

  @override
  Future<AuthSession> login({
    required String username,
    required String password,
  }) async {
    final session = AuthSession.fromJson(await _request(
      'POST',
      '/auth/login/',
      body: {'username': username.trim().toLowerCase(), 'password': password},
    ));
    await _storage.save(access: session.access, refresh: session.refresh);
    return session;
  }

  @override
  Future<User> me() async {
    final decoded = await _authenticatedRequest('GET', '/auth/me/');
    if (decoded is! Map<String, dynamic>) {
      throw const ApiException(
        statusCode: 500,
        code: 'server_error',
        message: 'Something went wrong. Please try again.',
      );
    }
    return User.fromJson(decoded);
  }

  @override
  Future<List<Map<String, dynamic>>> listCases() async {
    final decoded = await _authenticatedRequest('GET', '/cases/');
    if (decoded is! List) return [];
    return decoded
        .whereType<Map>()
        .map((e) => e.map((k, v) => MapEntry(k.toString(), v)))
        .toList();
  }

  @override
  Future<Map<String, dynamic>> createCaseRemote(
    Map<String, dynamic> payload,
  ) async {
    final decoded = await _authenticatedRequest(
      'POST',
      '/cases/',
      body: payload.map((k, v) => MapEntry(k, v as Object?)),
    );
    if (decoded is! Map<String, dynamic>) {
      throw const ApiException(
        statusCode: 500,
        code: 'server_error',
        message: 'Something went wrong. Please try again.',
      );
    }
    return decoded;
  }

  @override
  Future<List<CaseMessage>> listCaseMessages(String caseId) async {
    final decoded =
        await _authenticatedRequest('GET', '/cases/$caseId/messages/');
    if (decoded is! List) return [];
    return decoded
        .whereType<Map>()
        .map((e) =>
            CaseMessage.fromJson(e.map((k, v) => MapEntry(k.toString(), v))))
        .toList();
  }

  @override
  Future<CaseMessage> sendCaseMessage({
    required String caseId,
    required String body,
  }) async {
    final decoded = await _authenticatedRequest(
      'POST',
      '/cases/$caseId/messages/',
      body: {'body': body},
    );
    if (decoded is! Map<String, dynamic>) {
      throw const ApiException(
        statusCode: 500,
        code: 'server_error',
        message: 'Something went wrong. Please try again.',
      );
    }
    return CaseMessage.fromJson(decoded);
  }

  Future<void> _refresh() {
    final active = _refreshFuture;
    if (active != null) return active;

    final refresh = _performRefresh();
    _refreshFuture = refresh;
    return refresh.whenComplete(() {
      if (identical(_refreshFuture, refresh)) _refreshFuture = null;
    });
  }

  Future<void> _performRefresh() async {
    try {
      final refreshToken = await _storage.readRefresh();
      if (refreshToken == null) throw _sessionExpired;
      final response = await _request(
        'POST',
        '/auth/refresh/',
        body: {'refresh': refreshToken},
      );
      await _storage.save(
        access: response['access'] as String,
        refresh: response['refresh'] as String,
      );
    } on Object {
      await _storage.clear();
      throw _sessionExpired;
    }
  }

  @override
  Future<void> logout() async {
    try {
      final refresh = await _storage.readRefresh();
      if (refresh != null) {
        final access = await _storage.readAccess();
        await _request(
          'POST',
          '/auth/logout/',
          body: {'refresh': refresh},
          accessToken: access ?? '',
        );
      }
    } on Object {
      // Clearing local credentials is required even when the server is unavailable.
    } finally {
      await _storage.clear();
    }
  }

  @override
  Future<bool> hasSession() async => await _storage.readAccess() != null;
}
