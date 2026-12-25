import SwiftUI
let home = Bundle.main.bundleURL.deletingLastPathComponent()
let deviceID = (try? JSONDecoder().decode([String:String].self,from:Data(contentsOf:home.appendingPathComponent("local.json"))))?["device"] ?? "unconfigured"
let logFile = home.appendingPathComponent("Launchpad/latest.log")
@main struct Bridge: App {
 var body: some Scene { Window("NX Bridge",id:"main") { Panel() }.windowResizability(.contentSize).commands { CommandGroup(replacing:.newItem) {} } }
}
struct Panel: View {
 @State private var job:Process?
 @State private var online=false
 @State private var status="Ready for a game dump"
 @State private var detail="Drop a folder here or choose one below."
 @State private var file:FileHandle?
 @State private var failed=false
 @State private var hovered=false
 @AppStorage("full") var full=true
 @AppStorage("rate") var rate="Auto"
 @AppStorage("workers") var workers=6
 @AppStorage("counter") var counter=true
 @AppStorage("hdr") var hdr=false
 @State var queue=[URL]()
 @State var history=[String]()
 @State var current=""
 @State var progress:Double?
 @State var builds=[URL]()
 @State var only=false
 func reload(){
  builds=((try? FileManager.default.contentsOfDirectory(at:home.appendingPathComponent("Builds"),includingPropertiesForKeys:nil)) ?? []).filter{FileManager.default.fileExists(atPath:$0.appendingPathComponent("xcode/Gen/resources.env").path)}
 }
 func add(_ items:[URL]){
  queue.append(contentsOf:items)
  if job==nil && !queue.isEmpty { start(queue.removeFirst()) }
 }
 func start(_ url:URL,quick:Bool=false) {
  guard job == nil else {return}
  let p=Process()
  p.executableURL=URL(fileURLWithPath:"/usr/bin/caffeinate")
  p.arguments=["-i",home.appendingPathComponent("venv/bin/python").path,"-u",home.appendingPathComponent("Launchpad/install.py").path,url.path]
  current=url.lastPathComponent
  progress=nil
  if quick {p.arguments?.append("--settings")}
  if only {p.arguments?.append("--build-only")}
  var env=ProcessInfo.processInfo.environment
  env["NX_FULL"]=full ? "1":"0"
  env["NX_RATE"]=rate
  env["NX_COUNTER"]=counter ? "1":"0"
  env["NX_HDR"]=hdr ? "1":"0"
  env["NX_WORKERS"]=String(workers)
  p.environment=env
  do {
   if FileManager.default.fileExists(atPath:logFile.path) {
    try FileManager.default.moveItem(at:logFile,to:home.appendingPathComponent("Launchpad/run-"+UUID().uuidString+".log"))
   }
   try Data().write(to:logFile)
   let out=try FileHandle(forWritingTo:logFile)
   p.standardOutput=out;p.standardError=out
   file=try FileHandle(forReadingFrom:logFile)
   p.currentDirectoryURL=home
   try p.run()
   job=p;failed=false;status="Starting";detail=url.lastPathComponent
  } catch { failed=true;status="Could not start";detail=error.localizedDescription }
 }
 func refresh(){
  guard let p=job else{return}
  let running=p.isRunning
  if let bytes=try? file?.readToEnd(),!bytes.isEmpty {
   let lines=String(decoding:bytes,as:UTF8.self).split(whereSeparator:{$0.isNewline})
   if let step=lines.last(where:{$0.hasPrefix("◆ ")}) {status=String(step.dropFirst(2));progress=nil}
   if let last=lines.last {detail=String(last.prefix(320))
    if let m=detail.firstMatch(of:/([0-9]{1,3})%/),let n=Double(m.1){progress=n/100}}
  }
  if !running { failed=p.terminationStatus != 0; if failed {status="Stopped • check the log"};history.insert((failed ? "Failed   " : "Done   ")+current,at:0)
   job=nil;file=nil;progress=nil;reload()
   if !queue.isEmpty { start(queue.removeFirst()) } }
 }
 var body:some View {
  VStack(alignment:.leading,spacing:18){
   HStack{
    Image(systemName:"square.stack.3d.up.fill").font(.largeTitle).foregroundStyle(.mint)
    Text("NX Bridge").font(.title.bold())
    Spacer()
    Circle().fill(online ? Color.mint : .orange).frame(width:9,height:9)
    Text(online ? "iPhone connected" : "Waiting for iPhone").font(.callout)
   }
   HStack(alignment:.top,spacing:20){
    VStack(alignment:.leading,spacing:14){
     VStack(spacing:10){
      Image(systemName:"square.and.arrow.down.on.square").font(.largeTitle).foregroundStyle(.mint)
      Text("Drop game folders here").font(.title3.bold())
      Button(job == nil ? "Choose games…" : "Add to queue…"){
       let p=NSOpenPanel();p.canChooseDirectories=true;p.canChooseFiles=false;p.allowsMultipleSelection=true;p.directoryURL=home.deletingLastPathComponent()
       if p.runModal() == .OK {add(p.urls)}
      }.buttonStyle(.borderedProminent).tint(.teal).controlSize(.large)
     }.padding(18).frame(maxWidth:.infinity).background(.mint.opacity(hovered ? 0.2:0.07),in:RoundedRectangle(cornerRadius:16))
     HStack{Text("Prepared games").bold();Spacer();Button("Refresh"){reload()}}
     ScrollView{
      VStack(alignment:.leading){
       if builds.isEmpty {Text("Build a game to save it here.").foregroundStyle(.secondary)}
       ForEach(builds,id: \.self){ b in
        HStack{
         if let art=NSImage(contentsOf:home.appendingPathComponent("Launchpad/Icons/"+b.lastPathComponent+".jpg")){Image(nsImage:art).resizable().frame(width:42,height:42).cornerRadius(9)}
         let dir=b.appendingPathComponent("xcode/DmIOS.xcodeproj/xcshareddata/xcschemes")
         let title=(try? FileManager.default.contentsOfDirectory(atPath:dir.path))?.first?.components(separatedBy:" (").first
         Text(title ?? b.lastPathComponent).lineLimit(2)
         Spacer()
         Button("Apply settings"){start(b,quick:true)}.disabled(job != nil)
        }
       }
      }.frame(maxWidth:.infinity,alignment:.leading)
     }.frame(height:86)
     Text("Apply settings reuses shaders and skips game data. Install the full game first.").font(.caption).foregroundStyle(.secondary)
     Divider()
     HStack{Text("Queue · "+String(queue.count)).bold();Spacer();Button("Clear waiting"){queue=[]}.disabled(queue.isEmpty)}
     ScrollView{VStack(alignment:.leading){ForEach((queue.map{$0.lastPathComponent}+history).indices,id: \.self){i in Text((queue.map{$0.lastPathComponent}+history)[i])}}.frame(maxWidth:.infinity,alignment:.leading)}.frame(height:64)
    }.frame(width:355)
    VStack(alignment:.leading,spacing:15){
     Text("Installation defaults").font(.headline)
     HStack{
      Button("Battery"){full=false;rate="30";hdr=false;workers=3}
      Button("Balanced"){full=true;rate="30";hdr=false;workers=6}
      Button("Quality"){full=true;rate="60";hdr=true;workers=6}
     }
     Toggle("Full resolution",isOn:$full)
     Text("Docked mode and MetalFX where supported. Switch off on iPhone to use manual settings.").font(.caption).foregroundStyle(.secondary)
     Picker("FPS",selection:$rate){ForEach(["Auto","30","60"],id: \.self){Text($0)}}.pickerStyle(.segmented)
     Toggle("Show FPS",isOn:$counter)
     Toggle("HDR",isOn:$hdr)
     Text("Supported options only. Saved iPhone choices take priority.").font(.caption).foregroundStyle(.secondary)
     Divider()
     Stepper("Build workers · "+String(workers),value:$workers,in:1...8)
     Toggle("Build only · skip installation",isOn:$only)
     Button("Open builds folder"){NSWorkspace.shared.open(home.appendingPathComponent("Builds"))}
    }.toggleStyle(.switch).disabled(job != nil).padding(18).frame(width:326).background(.white.opacity(0.05),in:RoundedRectangle(cornerRadius:16))
   }
   Divider()
   HStack{if job != nil {ProgressView().controlSize(.small)}
    Text(status).bold().foregroundColor(failed ? .red : .primary);Spacer()
    Button("View log"){NSWorkspace.shared.open(logFile)}
   }
   if let progress {ProgressView(value:progress).tint(.mint)}
   Text(detail).font(.system(.caption,design:.monospaced)).lineLimit(3).foregroundStyle(.secondary).textSelection(.enabled).frame(height:44,alignment:.topLeading)
  }.padding(24).frame(width:750).preferredColorScheme(.dark).onAppear{reload()}
  .dropDestination(for:URL.self){items,_ in add(items);return true} isTargeted:{hovered=$0}
  .onReceive(Timer.publish(every:0.6,on:.main,in:.common).autoconnect()){_ in refresh()}
  .task {while !Task.isCancelled {
   online=await Task.detached {
    let p=Process();let pipe=Pipe();p.standardOutput=pipe;p.executableURL=URL(fileURLWithPath:"/usr/bin/xcrun");p.arguments=["devicectl","list","devices"]
    do {try p.run();return String(decoding:pipe.fileHandleForReading.readDataToEndOfFile(),as:UTF8.self).split(separator:"\n").contains{$0.contains(deviceID) && ($0.contains(" available (paired)") || $0.contains(" connected "))}} catch{return false}
   }.value
   try? await Task.sleep(for:.seconds(8))
  }}
 }
}
