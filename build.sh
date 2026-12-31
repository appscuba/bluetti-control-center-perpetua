#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APKTOOL_JAR="${APKTOOL_JAR:-$ROOT/tools/apktool.jar}"
APKTOOL_VERSION="2.11.1"
INPUT_APK="${INPUT_APK:-$ROOT/input/Bluetti_Control_Center_v3.4.0.apk}"
WORK="$ROOT/work/build"
DIST="$ROOT/dist"
BT_ROOT="${ANDROID_BUILD_TOOLS_DIR:-$ROOT/tools/android-build-tools}"
UNSIGNED="$DIST/BluettiControlCenter-3.4.1-perpetua-unsigned.apk"
ALIGNED="$DIST/BluettiControlCenter-3.4.1-perpetua-aligned.apk"
SIGNED="$DIST/BluettiControlCenter-3.4.1-perpetua.apk"

mkdir -p "$ROOT/tools" "$DIST"
if [[ ! -f "$APKTOOL_JAR" ]]; then
  curl -fsSL --retry 2 "https://github.com/iBotPeaches/Apktool/releases/download/v${APKTOOL_VERSION}/apktool_${APKTOOL_VERSION}.jar" -o "$APKTOOL_JAR"
fi

if [[ -n "${AAPT2_BIN:-}" && -x "$AAPT2_BIN" ]]; then
  AAPT2="$AAPT2_BIN"
else
  if [[ ! -x "$BT_ROOT/aapt2" || ! -x "$BT_ROOT/apksigner" || ! -x "$BT_ROOT/zipalign" ]]; then
    TMP="$(mktemp -d)"
    trap 'rm -rf "$TMP"' EXIT
    curl -fsSL --retry 2 "https://dl.google.com/android/repository/build-tools_r35_linux.zip" -o "$TMP/build-tools.zip"
    unzip -q "$TMP/build-tools.zip" -d "$TMP/extracted"
    AAPT2_SOURCE="$(find "$TMP/extracted" -type f -name aapt2 -print -quit)"
    APKSIGNER_SOURCE="$(find "$TMP/extracted" -type f -name apksigner -print -quit)"
    ZIPALIGN_SOURCE="$(find "$TMP/extracted" -type f -name zipalign -print -quit)"
    [[ -n "$AAPT2_SOURCE" && -n "$APKSIGNER_SOURCE" && -n "$ZIPALIGN_SOURCE" ]] || { echo "Faltan herramientas en el archivo oficial de Build Tools." >&2; exit 3; }
    SOURCE_DIR="$(dirname "$AAPT2_SOURCE")"
    mkdir -p "$BT_ROOT"
    cp "$AAPT2_SOURCE" "$APKSIGNER_SOURCE" "$ZIPALIGN_SOURCE" "$BT_ROOT/"
    cp -a "$SOURCE_DIR/lib" "$BT_ROOT/" 2>/dev/null || true
    cp -a "$SOURCE_DIR/lib64" "$BT_ROOT/" 2>/dev/null || true
    chmod +x "$BT_ROOT/aapt2" "$BT_ROOT/apksigner" "$BT_ROOT/zipalign"
    trap - EXIT
    rm -rf "$TMP"
  fi
  AAPT2="$BT_ROOT/aapt2"
fi

python3 "$ROOT/scripts/patch.py" --input "$INPUT_APK" --work "$WORK" --apktool "$APKTOOL_JAR" --aapt "$AAPT2" --output "$UNSIGNED"

if command -v zipalign >/dev/null 2>&1; then
  ZIPALIGN="$(command -v zipalign)"
elif [[ -x "$BT_ROOT/zipalign" ]]; then
  ZIPALIGN="$BT_ROOT/zipalign"
else
  echo "No se encontró zipalign." >&2
  exit 3
fi
if [[ -d "$BT_ROOT/lib64" ]]; then
  export LD_LIBRARY_PATH="$BT_ROOT/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
"$ZIPALIGN" -f -p 4 "$UNSIGNED" "$ALIGNED"
rm -f "$UNSIGNED"

if [[ "${BUILD_UNSIGNED:-0}" == "1" ]]; then
  echo "APK alineado y sin firma (listo para firmar): $ALIGNED"
  exit 0
fi
if [[ -z "${ANDROID_KEYSTORE:-}" || -z "${ANDROID_KEY_ALIAS:-}" || -z "${ANDROID_KEYSTORE_PASSWORD:-}" ]]; then
  echo "Falta firma: configura ANDROID_KEYSTORE, ANDROID_KEY_ALIAS y ANDROID_KEYSTORE_PASSWORD, o usa BUILD_UNSIGNED=1." >&2
  exit 2
fi
ANDROID_KEY_PASSWORD="${ANDROID_KEY_PASSWORD:-$ANDROID_KEYSTORE_PASSWORD}"
if command -v apksigner >/dev/null 2>&1; then
  APKSIGNER="$(command -v apksigner)"
elif [[ -x "$BT_ROOT/apksigner" ]]; then
  APKSIGNER="$BT_ROOT/apksigner"
else
  echo "No se encontró apksigner." >&2
  exit 3
fi
"$APKSIGNER" sign --ks "$ANDROID_KEYSTORE" --ks-key-alias "$ANDROID_KEY_ALIAS" \
  --ks-pass env:ANDROID_KEYSTORE_PASSWORD --key-pass env:ANDROID_KEY_PASSWORD \
  --out "$SIGNED" "$ALIGNED"
"$APKSIGNER" verify --verbose --print-certs "$SIGNED"
rm -f "$ALIGNED"
echo "APK firmado y verificado: $SIGNED"
