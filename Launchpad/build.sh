set -e
cd "$(dirname "$0")"
app="$PWD/../NX Bridge.app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
cat > "$app/Contents/Info.plist" <<'PL'
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>app.nxbridge.desktop</string>
<key>CFBundleExecutable</key><string>Bridge</string>
<key>CFBundleName</key><string>NX Bridge</string>
<key>CFBundleIconFile</key><string>Bridge.icns</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleVersion</key><string>1</string>
</dict></plist>
PL
swiftc -enable-bare-slash-regex -parse-as-library App.swift -o "$app/Contents/MacOS/Bridge"
swift ../nxnative/gui/make_icon.swift "$app/Contents/Resources/Bridge.icns"
codesign --force --sign - "$app"
if [ "${NX_NO_OPEN:-0}" != 1 ]; then open "$app"; fi
