#!/bin/sh
# Requires Android SDK 35, ECJ compiler, and a private test signing key.
set -eu
: "${ANDROID_SDK_ROOT:?Set ANDROID_SDK_ROOT}"
: "${ECJ_JAR:?Set ECJ_JAR}"
: "${APK_KEYSTORE:?Set APK_KEYSTORE outside the repository}"
: "${APK_KEY_PASSWORD:?Set APK_KEY_PASSWORD}"
source_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
build_dir=$(mktemp -d)
trap 'rm -rf "$build_dir"' EXIT
bt="$ANDROID_SDK_ROOT/build-tools/35.0.0"
android="$ANDROID_SDK_ROOT/platforms/android-35/android.jar"
mkdir -p "$build_dir/classes" "$build_dir/dex"
java -jar "$ECJ_JAR" -8 -classpath "$android" -d "$build_dir/classes" "$source_dir/src/org/lifelink/test/MainActivity.java"
"$bt/aapt" package -f -M "$source_dir/AndroidManifest.xml" -A "$source_dir/assets" -S "$source_dir/res" -I "$android" -F "$build_dir/unsigned.apk"
"$bt/d8" --lib "$android" --min-api 23 --output "$build_dir/dex" "$build_dir"/classes/org/lifelink/test/*.class
(cd "$build_dir/dex" && zip -q "$build_dir/unsigned.apk" classes.dex)
"$bt/zipalign" -f 4 "$build_dir/unsigned.apk" "$build_dir/aligned.apk"
"$bt/apksigner" sign --ks "$APK_KEYSTORE" --ks-pass env:APK_KEY_PASSWORD --out "${1:?Provide output APK path}" "$build_dir/aligned.apk"
"$bt/apksigner" verify --verbose "$1"
