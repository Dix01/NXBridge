import Foundation
@main struct Test {
 static func main() throws {
 let rows=try JSONDecoder().decode(SettingsFile.self,from:Data(contentsOf:URL(fileURLWithPath:CommandLine.arguments[1]))).settings
 let key="test."+UUID().uuidString
 let d=UserDefaults(suiteName:key)!
 defer{d.removePersistentDomain(forName:key)}
 d.set("0",forKey:"launcher.DM_OPMODE")
 let m=LauncherModel(rows,defaults:d)
 m.apply()
 precondition(String(cString:getenv("DM_OPMODE"))=="1" && String(cString:getenv("DM_PRESENT_UPSCALE"))=="metalfx")
 m.values["DM_BRIDGE_FULL"]="0"
 m.apply()
 precondition(String(cString:getenv("DM_OPMODE"))=="0" && String(cString:getenv("DM_PRESENT_UPSCALE"))=="off")
 precondition(LauncherModel(rows,defaults:d).values["DM_BRIDGE_FULL"]=="0")
 print("PASS")
 }}
