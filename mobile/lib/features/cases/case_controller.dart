import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../../core/api/api_client.dart';
import '../../core/models/case_message.dart';
import '../../core/secuirity/identity_crypto_service.dart';
import '../../core/secuirity/pii_scrubber_service.dart';
import '../../services/case_crypto_service.dart';
import 'models/case_model.dart';
import 'utils/pseudonym_generator.dart';

abstract class CaseStorage {
  Future<List<CaseModel>> load();
  Future<void> save(List<CaseModel> cases);
}

class SecureCaseStorage implements CaseStorage {
  SecureCaseStorage()
      : _storage = const FlutterSecureStorage(
          aOptions: AndroidOptions(),
        );

  final FlutterSecureStorage _storage;
  static const _casesKey = 'encrypted_cases';

  @override
  Future<List<CaseModel>> load() async {
    try {
      final raw = await _storage.read(key: _casesKey);
      if (raw == null || raw.isEmpty) return [];
      final decoded = jsonDecode(raw);
      if (decoded is! List) return [];
      return decoded
          .whereType<Map>()
          .map((item) => CaseModel.fromJson(
                item.map((k, v) => MapEntry(k.toString(), v)),
              ))
          .toList();
    } on MissingPluginException {
      return [];
    } on PlatformException {
      return [];
    } on FormatException {
      return [];
    } on UnsupportedError {
      return [];
    }
  }

  @override
  Future<void> save(List<CaseModel> cases) async {
    try {
      final payload = jsonEncode(cases.map((c) => c.toJson()).toList());
      await _storage.write(key: _casesKey, value: payload);
    } on MissingPluginException {
      // Ignore in widget/unit test environments without platform channels.
    } on PlatformException {
      // Best-effort local persistence.
    } on UnsupportedError {
      // Ignore on unsupported platforms.
    }
  }
}

class InMemoryCaseStorage implements CaseStorage {
  List<CaseModel> _stored = [];

  @override
  Future<List<CaseModel>> load() async => List<CaseModel>.from(_stored);

  @override
  Future<void> save(List<CaseModel> cases) async {
    _stored = List<CaseModel>.from(cases);
  }
}

abstract class ChatStorage {
  Future<List<CaseMessage>> load(String caseId);
  Future<void> save(String caseId, List<CaseMessage> messages);
}

class SecureChatStorage implements ChatStorage {
  SecureChatStorage()
      : _storage = const FlutterSecureStorage(
          aOptions: AndroidOptions(),
        );

  final FlutterSecureStorage _storage;

  @override
  Future<List<CaseMessage>> load(String caseId) async {
    try {
      final raw = await _storage.read(key: 'encrypted_chat_$caseId');
      if (raw == null || raw.isEmpty) return [];
      final decoded = jsonDecode(raw);
      if (decoded is! List) return [];
      return decoded
          .whereType<Map>()
          .map((item) => CaseMessage.fromJson(
                item.map((k, v) => MapEntry(k.toString(), v)),
              ))
          .toList();
    } on MissingPluginException {
      return [];
    } on PlatformException {
      return [];
    } on FormatException {
      return [];
    } on UnsupportedError {
      return [];
    }
  }

  @override
  Future<void> save(String caseId, List<CaseMessage> messages) async {
    try {
      final payload = jsonEncode(messages.map((m) => m.toJson()).toList());
      await _storage.write(key: 'encrypted_chat_$caseId', value: payload);
    } on MissingPluginException {
      // Ignore in widget/unit test environments without platform channels.
    } on PlatformException {
      // Best-effort local persistence.
    } on UnsupportedError {
      // Ignore on unsupported platforms.
    }
  }
}

class InMemoryChatStorage implements ChatStorage {
  final Map<String, List<CaseMessage>> _messagesByCase = {};

  @override
  Future<List<CaseMessage>> load(String caseId) async =>
      List<CaseMessage>.from(_messagesByCase[caseId] ?? const []);

  @override
  Future<void> save(String caseId, List<CaseMessage> messages) async {
    _messagesByCase[caseId] = List<CaseMessage>.from(messages);
  }
}

class CaseController extends ChangeNotifier {
  CaseController({
    ApiClient? api,
    CaseStorage? storage,
    ChatStorage? chatStorage,
  })  : _api = api,
        _storage = storage ?? SecureCaseStorage(),
        _chatStorage = chatStorage ?? SecureChatStorage();

  final ApiClient? _api;
  final CaseStorage _storage;
  final ChatStorage _chatStorage;
  final List<CaseModel> _cases = [];
  final Map<String, List<CaseMessage>> _messagesByCase = {};
  final PiiScrubberService _piiScrubber = PiiScrubberService();
  final IdentityCryptoService _identityCrypto = IdentityCryptoService();
  final CaseCryptoService _caseCrypto = CaseCryptoService();

  List<CaseModel> get cases => List.unmodifiable(_cases);

  List<CaseMessage> messagesFor(String caseId) =>
      List.unmodifiable(_messagesByCase[caseId] ?? const []);

  Future<void> loadCases() async {
    if (_cases.isEmpty) {
      final loaded = await _storage.load();
      if (loaded.isNotEmpty) {
        _cases.addAll(loaded);
        notifyListeners();
      }
    }
  }

  Future<void> loadMessages(String caseId) async {
    final local = await _chatStorage.load(caseId);
    if (local.isNotEmpty) {
      _messagesByCase[caseId] = local;
      notifyListeners();
    }

    if (_api != null) {
      try {
        final remote = await _api.listCaseMessages(caseId);
        if (remote.isNotEmpty && local.isEmpty) {
          _messagesByCase[caseId] = remote;
          await _chatStorage.save(caseId, remote);
          notifyListeners();
        } else if (remote.length > local.length) {
          _messagesByCase[caseId] = remote;
          await _chatStorage.save(caseId, remote);
          notifyListeners();
        }
        return;
      } catch (_) {
        // Keep local messages if offline or endpoint unavailable.
      }
    }

    if ((_messagesByCase[caseId] ?? const []).isEmpty) {
      final welcome = CaseMessage(
        id: 'welcome-$caseId',
        caseId: caseId,
        senderRole: 'counselor',
        body:
            'Welcome to CHDC E-Counselling. Your case is pseudonymous and private—send a message whenever you are ready.',
        createdAt: DateTime.now(),
      );
      _messagesByCase[caseId] = [welcome];
      await _chatStorage.save(caseId, _messagesByCase[caseId]!);
      notifyListeners();
    }
  }

  Future<CaseMessage> sendMessage({
    required String caseId,
    required String body,
  }) async {
    final trimmed = body.trim();
    if (trimmed.isEmpty) {
      throw ArgumentError.value(body, 'body', 'Message cannot be empty');
    }

    final scrubbedBody = await _piiScrubber.scrubNarrative(trimmed);
    CaseMessage sent;
    if (_api != null) {
      try {
        sent = await _api.sendCaseMessage(caseId: caseId, body: scrubbedBody);
      } catch (_) {
        sent = CaseMessage(
          id: DateTime.now().microsecondsSinceEpoch.toString(),
          caseId: caseId,
          senderRole: 'student',
          body: scrubbedBody,
          createdAt: DateTime.now(),
        );
      }
    } else {
      sent = CaseMessage(
        id: DateTime.now().microsecondsSinceEpoch.toString(),
        caseId: caseId,
        senderRole: 'student',
        body: scrubbedBody,
        createdAt: DateTime.now(),
      );
    }

    final current = List<CaseMessage>.from(_messagesByCase[caseId] ?? const []);
    current.add(sent);
    _messagesByCase[caseId] = current;
    await _chatStorage.save(caseId, current);
    notifyListeners();
    return sent;
  }

  /// Submits a new anonymized case request with on-device PII scrubbing
  /// and AES-256-GCM encryption of the student's phone number.
  Future<PrototypeCryptoSummary?> createCase({
    required String phoneNumber,
    required String category,
    required String description,
    String? matricNumber,
    List<CommitteeRolePublicKey>? committeePublicKeys,
  }) async {
    final caseId = CaseCryptoService.generateCaseUuid();

    // 1. Scrub incidental PII from the crisis narrative locally (Section 3.1)
    final scrubbedDescription = await _piiScrubber.scrubNarrative(description);

    // 2. Generate K_master and encrypt the student's phone number via AES-256-GCM (Section 4.1)
    final encryptedIdentity = await _identityCrypto.encryptIdentity(
      phoneNumber: phoneNumber,
      matricNumber: matricNumber,
    );
    PrototypeCryptoSummary? summary;
    CaseCryptoBundle? cryptoBundle;
    try {
      final prototypeKeys = committeePublicKeys ??
          await _caseCrypto.generatePrototypeCommitteeKeys();
      cryptoBundle = await _caseCrypto.createBundle(
        caseId: caseId,
        kMaster: encryptedIdentity.kMasterBytes,
        committeePublicKeys: prototypeKeys,
      );
      final payload = _caseCrypto.buildSubmissionPayload(
        caseId: caseId,
        caseName: category,
        encryptedIdentity: {
          'ciphertext': encryptedIdentity.cipherTextBase64,
          'nonce': encryptedIdentity.nonceBase64,
          'mac': encryptedIdentity.macBase64,
        },
        bundle: cryptoBundle,
      );
      final shardBStored = await _caseCrypto.isShardBStored(caseId);
      final payloadJson = payload.toJson();
      final payloadStructure = <String, dynamic>{
        'top_level_keys': payloadJson.keys.toList(growable: false),
        'encrypted_identity_keys':
            (payloadJson['encrypted_identity'] as Map<String, dynamic>)
                .keys
                .toList(growable: false),
        'committee_share_keys':
            (payloadJson['committee_role_shares'] as List<dynamic>)
                .cast<Map<String, dynamic>>()
                .map((share) => share.keys.toList(growable: false))
                .toList(growable: false),
      };
      summary = PrototypeCryptoSummary(
        caseId: caseId,
        caseName: category,
        hasEncryptedIdentity: payloadJson['encrypted_identity'] != null,
        hasWrappedKeyA: cryptoBundle.wrappedKeyA.isNotEmpty,
        hasShardA: cryptoBundle.shardA.isNotEmpty,
        hasWrappedKeyB: cryptoBundle.wrappedKeyB.isNotEmpty,
        committeeShareCount: cryptoBundle.encryptedCommitteeShares.length,
        shardBStored: shardBStored,
        payloadStructure: payloadStructure,
      );
      debugPrint(
        'PROTOTYPE CASE CRYPTO SUMMARY: '
        '${summary.toJson()} '
        '(raw keys and ciphertext values omitted)',
      );
    } finally {
      _identityCrypto.zeroKeyBuffer(encryptedIdentity.kMasterBytes);
    }

    final pseudonym = PseudonymGenerator.generate();
    final newCase = CaseModel(
      id: caseId,
      pseudonym: pseudonym,
      category: category,
      description: scrubbedDescription,
      encryptedPhoneCiphertext: encryptedIdentity.cipherTextBase64,
      encryptionNonce: encryptedIdentity.nonceBase64,
      encryptionMac: encryptedIdentity.macBase64,
      wrappedKeyA: cryptoBundle.wrappedKeyA,
      shardA: cryptoBundle.shardA,
      wrappedKeyB: cryptoBundle.wrappedKeyB,
      encryptedCommitteeShares: cryptoBundle.encryptedCommitteeShares,
      status: CaseStatus.open,
      createdAt: DateTime.now(),
    );

    _cases.insert(0, newCase);
    notifyListeners();
    await _storage.save(_cases);

    if (_api != null) {
      try {
        await _api.createCaseRemote({
          'id': newCase.id,
          'pseudonym': newCase.pseudonym,
          'category': newCase.category,
          'description': newCase.description,
          'encrypted_identity': {
            'ciphertext': newCase.encryptedPhoneCiphertext,
            'nonce': newCase.encryptionNonce,
            'mac': newCase.encryptionMac,
          },
          'wrapped_key_a': newCase.wrappedKeyA,
          'wrapped_key_b': newCase.wrappedKeyB,
          'shard_a': newCase.shardA,
          'committee_role_shares': newCase.encryptedCommitteeShares
              .map((share) => share.toJson())
              .toList(),
        });
      } catch (_) {
        // Local encrypted persistence still keeps the created case.
      }
    }

    return summary;
  }

  /// Prepares the Step 7 payload for the eventual backend case endpoint.
  Future<CaseSubmissionPayload> createCaseSubmission({
    required String caseId,
    required String caseName,
    required String phoneNumber,
    required String matricNumber,
    required List<CommitteeRolePublicKey> committeePublicKeys,
  }) async {
    final encryptedIdentity = await _identityCrypto.encryptIdentity(
      phoneNumber: phoneNumber,
      matricNumber: matricNumber,
    );
    try {
      final bundle = await _caseCrypto.createBundle(
        caseId: caseId,
        kMaster: encryptedIdentity.kMasterBytes,
        committeePublicKeys: committeePublicKeys,
      );
      final payload = _caseCrypto.buildSubmissionPayload(
        caseId: caseId,
        caseName: caseName,
        encryptedIdentity: {
          'ciphertext': encryptedIdentity.cipherTextBase64,
          'nonce': encryptedIdentity.nonceBase64,
          'mac': encryptedIdentity.macBase64,
        },
        bundle: bundle,
      );
      return CaseSubmissionPayload({
        ...payload.toJson(),
      });
    } finally {
      _identityCrypto.zeroKeyBuffer(encryptedIdentity.kMasterBytes);
    }
  }

  @override
  void dispose() {
    _piiScrubber.dispose();
    super.dispose();
  }
}
