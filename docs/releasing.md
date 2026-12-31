# Making a release

1. Raise the version in `android/app/AndroidManifest.xml` (`versionCode` and `versionName`) and in
   `ios/Prally.xcodeproj/project.pbxproj` (`CURRENT_PROJECT_VERSION` and `MARKETING_VERSION`, two places each).
2. Write `docs/releases/v0.5.0.md`. It becomes the text of the release.
3. Commit, then push a tag with the same name: `git tag v0.5.0 && git push origin main v0.5.0`.

GitHub then runs the tests, builds all three versions and makes the release out of them.

https://shahamarclicko.github.io/prally/ does not wait for a release. It follows `main`: every push goes online as soon as the
tests have passed.

## Signing the Android app

Android installs an update only if it is signed with the same key as the version before. The key of the official builds is not
in this repository. Give it to GitHub once, under Settings → Secrets and variables → Actions:

| Secret | Value |
|---|---|
| `ANDROID_KEY` | the PKCS12 file as text: `base64 < test.p12` |
| `ANDROID_KEY_PASSWORD` | its password |

Without these secrets the release has no APK. Then build it with the key on your own computer, name it `prally-android.apk`
and add it to the release by hand.

## Signing the iPhone app

`ios/sign.sh` signs the app with Apple's `codesign`, on GitHub as well as on your own Mac. An iPhone only opens the app if the
signature comes from an Apple developer account and the phone is listed in the provisioning profile. Give both to GitHub once:

| Secret | Value |
|---|---|
| `IOS_CERTIFICATE` | your certificate with its private key, exported from Keychain Access as a `.p12` file, as text: `base64 < certificate.p12` |
| `IOS_CERTIFICATE_PASSWORD` | the password you chose for that file |
| `IOS_PROFILE` | the provisioning profile as text: `base64 < prally.mobileprovision` |

Without these secrets the app gets an ad hoc signature, which an ordinary iPhone refuses.

To hand the app to anybody at all, archive it in Xcode and send it to TestFlight or the App Store.
