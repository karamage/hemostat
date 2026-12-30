#!/bin/sh
# dist/Penetra.app を作る。固定版の Blood を同梱するので、開発環境のない Mac でも検証まで動く。
set -eu
root=$(cd "$(dirname "$0")/.." && pwd -P); cd "$root"
tc=.toolchain/blood-0.0.27
app=dist/Penetra.app
[ "${1:-}" = "--no-build" ] || scripts/blood.sh build app --release -o .build/penetra
version=$(.build/penetra --version | awk '{print $2}')
rm -rf "$app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources/blood"
cp .build/penetra "$app/Contents/MacOS/Penetra"
cp assets/AppIcon.icns "$app/Contents/Resources/"
cp THIRD-PARTY-NOTICES.md "$app/Contents/Resources/"
# APFS の複製を使い、容量と時間を節約する。
cp -c "$tc/blood" "$app/Contents/Resources/blood/"
cp -cR "$tc/std-store" "$app/Contents/Resources/blood/"
cp "$tc/LICENSE" "$tc/THIRD-PARTY-NOTICES.md" "$tc/UNICODE-LICENSE.txt" "$app/Contents/Resources/blood/"
cat > "$app/Contents/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Penetra</string>
<key>CFBundleDisplayName</key><string>Penetra</string>
<key>CFBundleIdentifier</key><string>local.penetra.app</string>
<key>CFBundleExecutable</key><string>Penetra</string>
<key>CFBundleIconFile</key><string>AppIcon</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>$version</string>
<key>CFBundleVersion</key><string>1</string>
<key>CFBundleDevelopmentRegion</key><string>ja</string>
<key>CFBundleLocalizations</key><array><string>ja</string><string>en</string></array>
<key>LSMinimumSystemVersion</key><string>13.0</string>
<key>LSApplicationCategoryType</key><string>public.app-category.developer-tools</string>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
P
plutil -lint "$app/Contents/Info.plist" >/dev/null
# 配布用の署名はしない。このマシンで動かすための ad-hoc 署名だけを付ける。
# 同梱の blood は署名し直さない。バイト列が変わると、標準ライブラリの格納庫を読めなくなる。
codesign --force --sign - "$app" 2>/dev/null
codesign --verify --strict "$app"
cmp "$tc/blood" "$app/Contents/Resources/blood/blood"
echo "ok: $app ($(du -sh "$app" | cut -f1))"
