import com.android.apksig.ApkSigner;
import com.android.apksig.ApkVerifier;
import java.io.File;
import java.io.FileInputStream;
import java.security.KeyStore;
import java.security.PrivateKey;
import java.security.cert.X509Certificate;
import java.util.Collections;

/** Signs an APK and then checks it: Sign KEYSTORE PASSWORD IN OUT */
public final class Sign {
    public static void main(String[] a) throws Exception {
        KeyStore keys = KeyStore.getInstance("PKCS12");
        char[] word = a[1].toCharArray();
        try (FileInputStream in = new FileInputStream(a[0])) { keys.load(in, word); }
        String name = keys.aliases().nextElement();
        X509Certificate cert = (X509Certificate) keys.getCertificate(name);
        ApkSigner.SignerConfig who = new ApkSigner.SignerConfig.Builder(name, (PrivateKey) keys.getKey(name, word), Collections.singletonList(cert)).build();
        new ApkSigner.Builder(Collections.singletonList(who)).setInputApk(new File(a[2])).setOutputApk(new File(a[3]))
                .setMinSdkVersion(28).setV1SigningEnabled(false).setV2SigningEnabled(true).setV3SigningEnabled(true).build().sign();
        ApkVerifier.Result r = new ApkVerifier.Builder(new File(a[3])).setMinCheckedPlatformVersion(28).build().verify();
        if (!r.isVerified()) throw new IllegalStateException("The signature does not verify: " + r.getErrors());
        System.out.println("signed and verified (v2 " + r.isVerifiedUsingV2Scheme() + ", v3 " + r.isVerifiedUsingV3Scheme() + ")");
    }
}
