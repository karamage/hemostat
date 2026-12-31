#!/bin/sh
# dist/Hemostat.app を作る。Blood は同梱しない。検証とコードの解析には、scripts/setup.sh などで入れた v0.0.27 を使う。
# SIGN_IDENTITY に Developer ID の証明書を渡すと、公証に出せる署名を付ける。配布物は scripts/release.sh で作る。
set -eu
root=$(cd "$(dirname "$0")/.." && pwd -P); cd "$root"
tc=.toolchain/blood-0.0.27
app=dist/Hemostat.app
[ "${1:-}" = "--no-build" ] || scripts/blood.sh build app --release -o .build/hemostat
version=$(.build/hemostat --version | awk '{print $2}')
rm -rf "$app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources/blood"
cp .build/hemostat "$app/Contents/MacOS/Hemostat"
cp assets/AppIcon.icns "$app/Contents/Resources/"
cp THIRD-PARTY-NOTICES.md "$app/Contents/Resources/"
# 実行ファイルには Blood の標準ライブラリと ui などが組み込まれているので、ライセンスの全文を添える。
cp "$tc/LICENSE" "$tc/THIRD-PARTY-NOTICES.md" "$tc/UNICODE-LICENSE.txt" "$app/Contents/Resources/blood/"
cat > "$app/Contents/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Hemostat</string>
<key>CFBundleDisplayName</key><string>Hemostat</string>
<key>CFBundleIdentifier</key><string>io.github.karamage.Hemostat</string>
<key>CFBundleExecutable</key><string>Hemostat</string>
<key>CFBundleIconFile</key><string>AppIcon</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>$version</string>
<key>CFBundleVersion</key><string>1</string>
<key>CFBundleDevelopmentRegion</key><string>en</string>
<key>CFBundleLocalizations</key><array><string>en</string><string>ja</string></array>
<key>LSMinimumSystemVersion</key><string>15.0</string>
<key>LSApplicationCategoryType</key><string>public.app-category.developer-tools</string>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
P
plutil -lint "$app/Contents/Info.plist" >/dev/null
if [ -n "${SIGN_IDENTITY:-}" ]; then
  # 公証には Hardened Runtime と、Apple の時刻印が要る。
  codesign --force --options runtime --timestamp --sign "$SIGN_IDENTITY" "$app"
else
  # 指定がなければ、このマシンで動かすための ad-hoc 署名だけを付ける。
  codesign --force --sign - "$app" 2>/dev/null
fi
codesign --verify --strict "$app"
echo "ok: $app ($(du -sh "$app" | cut -f1))"
