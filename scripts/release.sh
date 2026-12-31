#!/bin/sh
# Developer ID で署名し、Apple の公証を受けた dist/Hemostat-版.dmg を作る。GitHub への公開はしない。
# 使い方: NOTARY_PROFILE=名前 scripts/release.sh
#   NOTARY_PROFILE  xcrun notarytool store-credentials で保存した資格情報の名前
#   SIGN_IDENTITY   署名に使う証明書。省略すると、キーチェーンの最初の Developer ID Application を使う
set -eu
root=$(cd "$(dirname "$0")/.." && pwd -P); cd "$root"
: "${NOTARY_PROFILE:?notarytool の資格情報の名前を指定してください}"
SIGN_IDENTITY=${SIGN_IDENTITY:-$(security find-identity -v -p codesigning | sed -n 's/.*"\(Developer ID Application:[^"]*\)".*/\1/p' | head -1)}
[ -n "$SIGN_IDENTITY" ] || { echo "Developer ID Application の証明書がキーチェーンにありません" >&2; exit 1; }
export SIGN_IDENTITY
# 名前の間違いに、ビルドの前に気づけるようにする。
xcrun notarytool history --keychain-profile "$NOTARY_PROFILE" >/dev/null

# 公証の結果を待つ。通らなくても notarytool は 0 で終わることがあるので、状態の表示で判断し、理由を出す。
notarize() {
  out=$(xcrun notarytool submit "$1" --keychain-profile "$NOTARY_PROFILE" --wait 2>&1) || true
  printf '%s\n' "$out"
  case "$out" in *"status: Accepted"*) return 0 ;; esac
  id=$(printf '%s\n' "$out" | sed -n 's/^ *id: //p' | head -1)
  [ -z "$id" ] || xcrun notarytool log "$id" --keychain-profile "$NOTARY_PROFILE" >&2
  return 1
}

scripts/package.sh
app=dist/Hemostat.app
version=$(/usr/libexec/PlistBuddy -c 'Print CFBundleShortVersionString' "$app/Contents/Info.plist")
dmg=dist/Hemostat-$version.dmg
stage=$(mktemp -d); trap 'rm -rf "$stage"' EXIT

# アプリにも公証の印を付ける。DMG から取り出した後、通信できないときでも開ける。
ditto -c -k --keepParent "$app" "$stage/Hemostat.zip"
notarize "$stage/Hemostat.zip"
xcrun stapler staple "$app"

mkdir "$stage/dmg"
ditto "$app" "$stage/dmg/Hemostat.app"
ln -s /Applications "$stage/dmg/Applications"
hdiutil create -volname Hemostat -srcfolder "$stage/dmg" -fs HFS+ -format UDZO -ov "$dmg" >/dev/null
codesign --force --timestamp --sign "$SIGN_IDENTITY" "$dmg"
notarize "$dmg"
xcrun stapler staple "$dmg"

spctl --assess --type execute -v "$app"
spctl --assess --type open --context context:primary-signature -v "$dmg"
shasum -a 256 "$dmg"
