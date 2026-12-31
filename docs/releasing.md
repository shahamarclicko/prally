# Making a release

1. Raise the version in `android/app/AndroidManifest.xml` (`versionCode` and `versionName`) and in
   `ios/Prally.xcodeproj/project.pbxproj` (`CURRENT_PROJECT_VERSION` and `MARKETING_VERSION`, two places each).
2. Write `docs/releases/v0.5.0.md`. It becomes the text of the release.
3. Commit, then push a tag with the same name: `git tag v0.5.0 && git push origin main v0.5.0`.

GitHub then runs the tests, builds all three versions and makes the release out of them.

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

GitHub builds the iPhone app unsigned. To install it on a phone, open the project in Xcode and choose your team. To hand it to
others you need a paid Apple developer account: archive the app in Xcode and send it to TestFlight or the App Store.
