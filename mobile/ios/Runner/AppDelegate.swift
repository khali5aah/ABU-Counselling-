import Flutter
import UIKit
import Security
import LocalAuthentication

@main
@objc class AppDelegate: FlutterAppDelegate, FlutterImplicitEngineDelegate {
  private let channelName = "ng.chdc.counselling/identity_keys"
  private let deviceTag = "ng.chdc.counselling.device-p256".data(using: .utf8)!
  private let approvalTag = "ng.chdc.counselling.approval-p256".data(using: .utf8)!

  override func application(
    _ application: UIApplication,
    didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?
  ) -> Bool {
    return super.application(application, didFinishLaunchingWithOptions: launchOptions)
  }

  func didInitializeImplicitFlutterEngine(_ engineBridge: FlutterImplicitEngineBridge) {
    GeneratedPluginRegistrant.register(with: engineBridge.pluginRegistry)
    guard let messenger = engineBridge.applicationRegistrar?.messenger() else { return }
    let channel = FlutterMethodChannel(name: channelName, binaryMessenger: messenger)
    channel.setMethodCallHandler { [weak self] call, result in
      self?.handle(call, result: result)
    }
  }

  private func handle(_ call: FlutterMethodCall, result: @escaping FlutterResult) {
    switch call.method {
    case "isBiometricAvailable":
      let context = LAContext()
      var error: NSError?
      result(context.canEvaluatePolicy(.deviceOwnerAuthenticationWithBiometrics, error: &error))
    case "createDeviceKey":
      do { _ = try createKey(tag: deviceTag, authenticated: false); result(nil) }
      catch { result(FlutterError(code: "KEY_ERROR", message: "Key operation failed", details: nil)) }
    case "createApprovalKey":
      do { _ = try createKey(tag: approvalTag, authenticated: true); result(nil) }
      catch { result(FlutterError(code: "KEY_ERROR", message: "Key operation failed", details: nil)) }
    case "devicePublicKeyDer":
      do { result(try spkiBase64(tag: deviceTag)) }
      catch { result(FlutterError(code: "KEY_ERROR", message: "Key operation failed", details: nil)) }
    case "approvalPublicKeyDer":
      do { result(try spkiBase64(tag: approvalTag)) }
      catch { result(FlutterError(code: "KEY_ERROR", message: "Key operation failed", details: nil)) }
    case "signWithDeviceKey":
      sign(tag: deviceTag, arguments: call.arguments, authenticated: false, result: result)
    case "signWithApprovalKey":
      sign(tag: approvalTag, arguments: call.arguments, authenticated: true, result: result)
    default:
      result(FlutterMethodNotImplemented)
    }
  }

  private func createKey(tag: Data, authenticated: Bool) throws -> SecKey {
    if let existing = SecKeyCopyMatching([
      kSecClass: kSecClassKey,
      kSecAttrApplicationTag: tag,
      kSecAttrKeyType: kSecAttrKeyTypeECSECPrimeRandom,
      kSecReturnRef: true
    ] as CFDictionary, nil) {
      return existing as! SecKey
    }

    var attributes: [String: Any] = [
      kSecAttrKeyType as String: kSecAttrKeyTypeECSECPrimeRandom,
      kSecAttrKeySizeInBits as String: 256,
      kSecAttrTokenID as String: kSecAttrTokenIDSecureEnclave,
      kSecPrivateKeyAttrs as String: [
        kSecAttrIsPermanent as String: true,
        kSecAttrApplicationTag as String: tag,
        kSecAttrAccessible as String: kSecAttrAccessibleWhenPasscodeSetThisDeviceOnly
      ]
    ]
    if authenticated {
      var acError: Unmanaged<CFError>?
      if let access = SecAccessControlCreateWithFlags(
        nil,
        kSecAttrAccessibleWhenPasscodeSetThisDeviceOnly,
        [.privateKeyUsage, .biometryCurrentSet],
        &acError
      ) {
        var privateAttrs = attributes[kSecPrivateKeyAttrs as String] as! [String: Any]
        privateAttrs[kSecAttrAccessControl as String] = access
        attributes[kSecPrivateKeyAttrs as String] = privateAttrs
      } else {
        throw acError!.takeRetainedValue()
      }
    }
    var error: Unmanaged<CFError>?
    guard let key = SecKeyCreateRandomKey(attributes as CFDictionary, &error) else {
      throw error!.takeRetainedValue()
    }
    return key
  }

  private func privateKey(tag: Data) -> SecKey? {
    var item: CFTypeRef?
    let status = SecItemCopyMatching([
      kSecClass: kSecClassKey,
      kSecAttrApplicationTag: tag,
      kSecAttrKeyType: kSecAttrKeyTypeEC,
      kSecReturnRef: true
    ] as CFDictionary, &item)
    guard status == errSecSuccess else { return nil }
    return item as! SecKey
  }

  private func spkiBase64(tag: Data) throws -> String {
    guard let privateKey = privateKey(tag: tag),
          let publicKey = SecKeyCopyPublicKey(privateKey),
          let raw = SecKeyCopyExternalRepresentation(publicKey, nil) as Data? else {
      throw NSError(domain: "chdc", code: 1)
    }
    let spkiPrefix = Data([
      0x30,0x59,0x30,0x13,0x06,0x07,0x2a,0x86,0x48,0xce,0x3d,
      0x02,0x01,0x06,0x08,0x2a,0x86,0x48,0xce,0x3d,0x03,0x01,
      0x07,0x03,0x42,0x00
    ])
    let point = raw.count == 65 ? raw : raw as Data
    var der = spkiPrefix
    der.append(point)
    return der.base64EncodedString()
  }

  private func sign(tag: Data, arguments: Any?, authenticated: Bool, result: @escaping FlutterResult) {
    guard let map = arguments as? [String: Any],
          let bytes = map["bytes"] as? [Int],
          let privateKey = privateKey(tag: tag) else {
      result(FlutterError(code: "KEY_ERROR", message: "Key operation failed", details: nil))
      return
    }
    let data = Data(bytes.map(UInt8.init))
    var error: Unmanaged<CFError>?
    guard let signature = SecKeyCreateSignature(
      privateKey,
      .ecdsaSignatureMessageX962SHA256,
      data as CFData,
      &error
    ) as Data? else {
      result(FlutterError(code: authenticated ? "BIOMETRIC_ERROR" : "KEY_ERROR",
                         message: "Key operation failed",
                         details: nil))
      return
    }
    result(signature.map { Int($0) })
  }
}
