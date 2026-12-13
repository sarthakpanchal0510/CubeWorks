# CubeWorks for Android

CubeWorks runs the same self-contained HTML in a browser and in Android WebView. The app bundles its solver worker, fonts, lessons, algorithms, and patterns. The Android wrapper uses a local HTTPS origin for browser storage and requests no internet permission.

Version 1.0.6 adds three learning views. Choose Target pieces (Pair only in F2L), Whole stage (First two layers in F2L), or Full cube. The view follows the physical stickers through turns and is remembered locally.

Version 1.0.5 adds the Speedcubing methods section to the dashboard and Learn to solve. Compare five methods, inspect before-and-after cube positions, and open a course or a signature drill. The new Petrus course covers five stages with offline practice.

Version 1.0.4 adds searchable visual case practice to all 15 stages. Open **Learn to solve → Advanced methods → CFOP → Finish the F2L pairs** or open the bundled HTML with `#learn/cfop/f2l`. Each case includes an exact physical setup, recognition cues and move playback. The Algorithm library also includes visual category cards, direct links to the matching CFOP drills, automatic case loading and a search bar that reappears when scrolling up. The CMLL, ZBLS and ZBLL listings adapt the [Alg-Trainer catalog](https://github.com/tao-yu/Alg-Trainer) under its MIT license, reproduced inside the offline HTML. Cross, EOLine and blockbuilding have worked position drills.

Version 1.0.3 adds four advanced 3×3 methods with continuous worked solves and per-stage progress. Open **Learn to solve → Advanced methods**.

Version 1.0.2 adds Anaconda, Zig Zag (the six-S variant), and Gift Box to Pattern Lab.

Version 1.0.1 fixes narrow-screen lesson layout, keyboard navigation, and timer recovery when storage is unavailable. Cancel attempt discards an active inspection or solve and keeps its scramble. On Android, Back dismisses an open dialog or menu before navigating through the page history. Choose **Save offline HTML** in the sidebar to export the bundled page through the system file picker.

## Build on Windows (Android Studio)

1. Install Android Studio, Android SDK Platform 36, and Android SDK Build Tools 35.0.0 using its SDK Manager. Use JDK 17 or the compatible bundled Android Studio JDK. Accept SDK licenses.
2. Extract this ZIP, then open the folder containing `settings.gradle` in Android Studio. Alternatively, double-click `Build-Android.bat`; it uses the installed SDK and downloads/checksums Gradle 8.13 if needed. The Gradle plugin and dependencies also require internet access on the first build.
3. The script builds and copies `output/CubeWorks.apk` (debug-signed, installable) and `output/CubeWorks-unsigned.aab` (unsigned release bundle). Or run `gradle :app:assembleDebug :app:bundleRelease` using Gradle 8.13. The raw output paths are `app/build/outputs/apk/debug/app-debug.apk` and `app/build/outputs/bundle/release/app-release.aab`.

## Automated cloud build (GitHub Actions)

If you prefer not to install Android Studio, create a private GitHub repository, upload the extracted project contents (including `.github/workflows/android.yml`), and run **Actions > Build CubeWorks Android > Run workflow**. Download the `CubeWorks-Android-build` artifact after a successful run. The included workflow builds an APK and unsigned AAB without using Lovable. GitHub Actions usage is subject to your account's limits. Do not upload a signing key or password to the repository.

## Release signing / Google Play

The debug APK is for testing or personal installation. An AAB is not directly installable; Google Play generates APKs from it. For distribution, use Android Studio's **Build > Generate Signed App Bundle / APK** to create a release-signed AAB using your own upload key. Alternatively set the four environment variables `CUBEWORKS_KEYSTORE` (absolute path), `CUBEWORKS_STORE_PASSWORD`, `CUBEWORKS_KEY_ALIAS`, and `CUBEWORKS_KEY_PASSWORD` before running the build script. Keep the key and credentials securely backed up; they are not included. For a production-signed APK use the same Android Studio menu and select APK. Verify the unique package ID and Google Play's current submission requirements before publishing.

## Technical settings

- App label: CubeWorks
- Application ID: `com.cubeworks.offline` (chosen default; change before publishing if required)
- Version: 1.0.6 (version code 7)
- Min SDK 26 (Android 8); target/compile SDK 36 (Android 16).
- Requires an up-to-date Android System WebView/Chrome for modern JavaScript features.
- No additional camera/storage/internet permissions; exports use the system document picker.

## Verification

Gradle 8.13 and JDK 17 built the debug APK and unsigned release AAB against API 36. Android lint reported zero errors and three warnings concerning WebView JavaScript, backup configuration, and the API 33 back-navigation manifest attribute. The debug APK signature was verified. The HTML in the APK and AAB matches the standalone file.

The browser regression tests cover viewport width and keyboard focus, solving and playback for both puzzle sizes, lessons, advanced method stage invariants, saved cases, pattern targets, guided builds, reverse playback, pattern challenges, inspection penalties, averages, timer edits and undo, and a storage failure during a session. The tests use the bundled asset and reject external page requests.

To rerun from the extracted project with Python and Playwright installed:

```sh
python -m playwright install chromium
python -m unittest discover -s tests -v
```

Set `CHROMIUM_PATH` to use an existing Chromium executable. Run `gradle :app:lintDebug` for Android static analysis. Native back gestures, document-provider export, and installation on hardware still need an Android device check.
