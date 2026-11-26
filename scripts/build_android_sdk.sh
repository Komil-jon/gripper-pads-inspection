#!/usr/bin/env bash
# Reproducible SDK-only alternative for this dependency-free native shell.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
variant=debug
package=uk.ac.bham.grippercapture
label='Gripper Capture'
if [ "${1:-}" = '--standalone-field-test' ]; then
  variant=fieldTest
  package=uk.ac.bham.grippercapture.fieldtest
  label='Gripper Field Test'
  shift
fi
if [ "$#" -ne 0 ]; then echo 'Usage: build_android_sdk.sh [--standalone-field-test]'; exit 1; fi
sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
if [ -z "$sdk" ]; then echo 'Set ANDROID_HOME to the Android SDK directory.'; exit 1; fi
build_tools="$sdk/build-tools/35.0.0"
android_jar="$sdk/platforms/android-35/android.jar"
for tool in aapt2 d8 zipalign apksigner; do
  if [ ! -x "$build_tools/$tool" ]; then echo "Missing $build_tools/$tool; install build-tools;35.0.0"; exit 1; fi
done
if [ ! -f "$android_jar" ]; then echo 'Install platforms;android-35'; exit 1; fi
version_code=$(sed -n "s/.*versionCode \([0-9]*\).*/\1/p" android/app/build.gradle | head -1)
version_name=$(sed -n "s/.*versionName '\([^']*\)'.*/\1/p" android/app/build.gradle | head -1)
build_dir="$PWD/android/app/build/sdk-only-$variant"
out_dir="$PWD/android/app/build/outputs/apk/$variant"
mkdir -p "$build_dir/classes" "$build_dir/dex" "$out_dir"
python3 - "$build_dir" "$package" "$label" <<'PY'
from pathlib import Path
import sys
s=Path('android/app/src/main/AndroidManifest.xml').read_text()
s=s.replace('<manifest xmlns:', '<manifest package="'+sys.argv[2]+'" xmlns:')
s=s.replace('${appLabel}',sys.argv[3])
Path(sys.argv[1],'AndroidManifest.xml').write_text(s)
PY
javac -source 17 -target 17 -classpath "$android_jar" -d "$build_dir/classes" android/app/src/main/java/uk/ac/bham/grippercapture/*.java
jar --create --file "$build_dir/classes.jar" -C "$build_dir/classes" .
"$build_tools/d8" --lib "$android_jar" --min-api 26 --output "$build_dir/dex" "$build_dir/classes.jar"
"$build_tools/aapt2" link -o "$build_dir/base.apk" --manifest "$build_dir/AndroidManifest.xml" -I "$android_jar" --min-sdk-version 26 --target-sdk-version 35 --version-code "$version_code" --version-name "$version_name" -A android/app/src/main/assets
python3 - "$build_dir" <<'PY'
import sys,zipfile
from pathlib import Path
p=Path(sys.argv[1])
with zipfile.ZipFile(p/'base.apk','a',compression=zipfile.ZIP_DEFLATED) as z:z.write(p/'dex/classes.dex','classes.dex')
PY
"$build_tools/zipalign" -f -p 4 "$build_dir/base.apk" "$build_dir/aligned.apk"
key="${GRIPPER_DEBUG_KEYSTORE:-$HOME/.android/debug.keystore}"
if [ ! -f "$key" ]; then
  mkdir -p -- "$(dirname -- "$key")"
  keytool -genkeypair -keystore "$key" -storepass android -keypass android -alias androiddebugkey -dname 'CN=Android Debug,O=Android,C=GB' -keyalg RSA -keysize 2048 -validity 10000
fi
"$build_tools/apksigner" sign --ks "$key" --ks-key-alias androiddebugkey --ks-pass pass:android --key-pass pass:android --out "$out_dir/app-$variant.apk" "$build_dir/aligned.apk"
"$build_tools/apksigner" verify --verbose "$out_dir/app-$variant.apk"
echo "APK: $out_dir/app-$variant.apk"
