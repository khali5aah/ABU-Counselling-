package ng.chdc.counselling

import io.flutter.embedding.android.FlutterFragmentActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodCall
import io.flutter.plugin.common.MethodChannel
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.os.Build
import androidx.biometric.BiometricManager
import androidx.biometric.BiometricPrompt
import androidx.core.content.ContextCompat
import java.security.KeyPair
import java.security.KeyPairGenerator
import java.security.KeyStore
import java.security.Signature
import java.security.spec.ECGenParameterSpec
import android.util.Base64
import android.os.Bundle
import android.content.pm.ApplicationInfo
import android.view.WindowManager

class MainActivity: FlutterFragmentActivity() {
    companion object {
        private const val CHANNEL = "ng.chdc.counselling/identity_keys"
        private const val DEVICE_ALIAS = "chdc_device_p256"
        private const val APPROVAL_ALIAS = "chdc_approval_p256"
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if ((applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE) == 0) {
            window.setFlags(
                WindowManager.LayoutParams.FLAG_SECURE,
                WindowManager.LayoutParams.FLAG_SECURE,
            )
        }
    }

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, CHANNEL)
            .setMethodCallHandler { call, result -> handle(call, result) }
    }

    private fun handle(call: MethodCall, result: MethodChannel.Result) {
        try {
            when (call.method) {
                "isBiometricAvailable" -> {
                    val status = BiometricManager.from(this)
                        .canAuthenticate(BiometricManager.Authenticators.BIOMETRIC_STRONG)
                    result.success(status == BiometricManager.BIOMETRIC_SUCCESS)
                }
                "createDeviceKey" -> {
                    createKey(DEVICE_ALIAS, authenticated = false)
                    result.success(null)
                }
                "createApprovalKey" -> {
                    createKey(APPROVAL_ALIAS, authenticated = true)
                    result.success(null)
                }
                "devicePublicKeyDer" -> result.success(publicDer(DEVICE_ALIAS))
                "approvalPublicKeyDer" -> result.success(publicDer(APPROVAL_ALIAS))
                "signWithDeviceKey" -> {
                    val bytes = bytesArgument(call)
                    val signature = Signature.getInstance("SHA256withECDSA")
                    signature.initSign(privateKey(DEVICE_ALIAS))
                    signature.update(bytes)
                    result.success(signature.sign())
                }
                "signWithApprovalKey" -> signApproval(call, result)
                else -> result.notImplemented()
            }
        } catch (error: Throwable) {
            result.error("KEY_ERROR", "Key operation failed", null)
        }
    }

    private fun createKey(alias: String, authenticated: Boolean) {
        val existing = keyStore().getKey(alias, null)
        if (existing != null) return

        val purposes = KeyProperties.PURPOSE_SIGN or KeyProperties.PURPOSE_VERIFY
        val builder = KeyGenParameterSpec.Builder(alias, purposes)
            .setAlgorithmParameterSpec(ECGenParameterSpec("secp256r1"))
            .setDigests(KeyProperties.DIGEST_SHA256)
            .setKeySize(256)
        if (authenticated) {
            requireBiometricAuthentication(builder)
        }
        try {
            val strongBoxBuilder = KeyGenParameterSpec.Builder(alias, purposes)
                .setAlgorithmParameterSpec(ECGenParameterSpec("secp256r1"))
                .setDigests(KeyProperties.DIGEST_SHA256)
                .setKeySize(256)
                .setIsStrongBoxBacked(true)
            if (authenticated) {
                requireBiometricAuthentication(strongBoxBuilder)
            }
            val generator = KeyPairGenerator.getInstance(
                KeyProperties.KEY_ALGORITHM_EC,
                "AndroidKeyStore",
            )
            generator.initialize(strongBoxBuilder.build())
            generator.generateKeyPair()
        } catch (_: Throwable) {
            val generator = KeyPairGenerator.getInstance(
                KeyProperties.KEY_ALGORITHM_EC,
                "AndroidKeyStore",
            )
            generator.initialize(builder.build())
            generator.generateKeyPair()
        }
    }

    private fun requireBiometricAuthentication(builder: KeyGenParameterSpec.Builder) {
        builder.setUserAuthenticationRequired(true)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            builder.setUserAuthenticationParameters(
                0,
                KeyProperties.AUTH_BIOMETRIC_STRONG,
            )
        } else {
            builder.setUserAuthenticationValidityDurationSeconds(-1)
        }
    }

    private fun keyStore(): KeyStore {
        val store = KeyStore.getInstance("AndroidKeyStore")
        store.load(null)
        return store
    }

    private fun bytesArgument(call: MethodCall): ByteArray =
        when (val value = call.argument<Any>("bytes")) {
            is ByteArray -> value
            is List<*> -> ByteArray(value.size) { index ->
                (value[index] as? Number)?.toByte()
                    ?: throw IllegalArgumentException("Invalid byte value")
            }
            else -> throw IllegalArgumentException("Missing byte data")
        }

    private fun privateKey(alias: String): java.security.PrivateKey =
        keyStore().getKey(alias, null) as java.security.PrivateKey

    private fun publicDer(alias: String): String {
        val publicKey = keyStore().getCertificate(alias).publicKey
        return Base64.encodeToString(publicKey.encoded, Base64.NO_WRAP)
    }

    private fun signApproval(call: MethodCall, result: MethodChannel.Result) {
        val bytes = bytesArgument(call)
        val signature = Signature.getInstance("SHA256withECDSA")
        try {
            signature.initSign(privateKey(APPROVAL_ALIAS))
        } catch (error: Throwable) {
            result.error("KEY_ERROR", "Key operation failed", null)
            return
        }

        val executor = ContextCompat.getMainExecutor(this)
        val prompt = BiometricPrompt(
            this,
            executor,
            object : BiometricPrompt.AuthenticationCallback() {
                override fun onAuthenticationSucceeded(auth: BiometricPrompt.AuthenticationResult) {
                    try {
                        val cryptoSignature = auth.cryptoObject?.signature
                            ?: signature
                        cryptoSignature.update(bytes)
                        result.success(cryptoSignature.sign())
                    } catch (_: Throwable) {
                        result.error("KEY_ERROR", "Key operation failed", null)
                    }
                }

                override fun onAuthenticationError(code: Int, message: CharSequence) {
                    result.error("BIOMETRIC_ERROR", message.toString(), null)
                }

                override fun onAuthenticationFailed() {
                    // The prompt remains open for another attempt.
                }
            },
        )
        val promptInfo = BiometricPrompt.PromptInfo.Builder()
            .setTitle("CHDC approval")
            .setSubtitle("Authenticate to use your approval key")
            .setNegativeButtonText("Cancel")
            .setAllowedAuthenticators(BiometricManager.Authenticators.BIOMETRIC_STRONG)
            .build()
        prompt.authenticate(promptInfo, BiometricPrompt.CryptoObject(signature))
    }
}