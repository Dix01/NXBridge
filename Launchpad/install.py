from artwork import fallback
import os, sys, subprocess as sp, time, tempfile, shutil, plistlib, fcntl
from pathlib import Path as P
root=P(__file__).resolve().parents[1]
repo=root/'nxnative'
sys.path.insert(0,str(repo/'scripts'))
import pack_dump as dump
os.environ.update(PATH=f"{root}/venv/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin",J=os.getenv('NX_WORKERS','6'),DMSH_PROCS=os.getenv('NX_WORKERS','6'),ROMFS_PUSH_VIA='devicectl')
import json
config=json.loads((root/'local.json').read_text()) if (root/'local.json').exists() else {}
device=config.get('device','')
def connected():
    return any(device in s and (' available (paired)' in s or ' connected ' in s) for s in sp.check_output(['xcrun','devicectl','list','devices'],text=True).splitlines())
def run(*args):
    sp.run(args,check=True,stdin=sp.DEVNULL,cwd=repo)
def stage(s): print('◆ '+s,flush=True)
def prepare(src,tmp):
    if not src.is_dir(): raise ValueError('Choose an extracted game folder.')
    if (src/'updates').is_dir() and dump.is_dump(src):
        tid,versions,_=dump.scan(src)
        return src,f'{tid:016X}'
    folder=src/'base' if (src/'base/exefs').is_dir() else src
    flat=(folder/'main.npdm').is_file()
    exe=folder if flat else folder/'exefs'
    rom=folder/'romfs'
    if not (exe/'main.npdm').is_file() or not (exe/'main').is_file():
        raise ValueError('Select the folder containing ExeFS and RomFS or a combined dump with main and main.npdm.')
    tid=f"{dump.program_id(exe/'main.npdm'):016X}"
    profile=repo/'dm/games'/tid/'game.tsv'
    with (exe/'main').open('rb') as f: header=f.read(80)
    if header[:4]!=b'NSO0': raise ValueError('Invalid main executable.')
    version=0
    if profile.exists():
        for line in profile.read_text().splitlines():
            if line.startswith('build\t') and 'main='+header[64:80].hex() in line.lower():
                version=int(line.split()[1][1:])
    dest=tmp/'updates'/str(version) if version else tmp/'base'
    dest.mkdir(parents=True)
    if flat:
        (dest/'exefs').mkdir()
        (dest/'romfs').mkdir()
        for child in folder.iterdir():
            n=child.name
            if n in ['.DS_Store','native-build','icon.png','icon.jpeg','AppIcon.png','control','icon.jpg','control.nacp','romfs'] or n.endswith(('.rar','.nsp','.xci','.download')): continue
            code=n in ('main','main.npdm','sdk','rtld') or n.startswith('subsdk')
            if code or not rom.is_dir(): (dest/('exefs' if code else 'romfs')/n).symlink_to(child)
        if rom.is_dir():
            (dest/'romfs').rmdir()
            (dest/'romfs').symlink_to(rom)
    else:
        (dest/'exefs').symlink_to(exe)
        (dest/'romfs').symlink_to(rom)
    for n in ['control','icon.jpg','control.nacp']:
        if (folder/n).exists(): (dest/n).symlink_to(folder/n)
    if (src/'dlc').is_dir(): (tmp/'dlc').symlink_to(src/'dlc')
    if not (dest/'romfs').is_dir() or not any((dest/'romfs').iterdir()): raise ValueError('Missing or empty RomFS.')
    dump.scan(tmp)
    print(tid,'•',dest.relative_to(tmp))
    return tmp,tid
def check_title(manifest, expected):
    import json
    actual = json.loads(manifest.read_text()).get('game')
    if not isinstance(actual, str) or actual.upper() != expected.upper():
        raise ValueError(f'Wrong game: selected {expected}, found {actual}. Installation blocked.')

def main():
    stage('Checking game files')
    src=P(sys.argv[1]).resolve()
    lock=open(root/'Launchpad/build.lock','w')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    with tempfile.TemporaryDirectory() as t:
        quick='--settings' in sys.argv
        if quick:
            if src.parent!=root/'Builds' or not (src/'xcode/Gen/resources.env').exists(): raise ValueError('Choose a prepared build')
            tid=src.name
        else: source,tid=prepare(src,P(t))
        work=root/'Builds'/tid
        if not quick and work.is_relative_to(src): raise ValueError('Choose just the game folder.')
        team=config.get('team')
        if not team or not device: raise ValueError("Run setup.sh first")
        bundle='app.nxbridge.t'+team.lower()+'.g'+tid.lower()
        if '--check' in sys.argv: print('Phone online:',connected()); return
        if not quick:
            stage('Preparing game and compiling shaders')
            run(sys.executable,'scripts/build_ipa_from_nsp.py',source,'--work-dir',work,'--prepare-xcode','--romfs','separate','--bundle-id',bundle,'--team-id',team,'--gpu','none','--progress','lines','--expect-title-id',tid,*fallback(src,tid))
        stage('Building and signing for iPhone')
        if tid=="01008DD013200000":
            from ori_fps import configure
            configure(work)
        import quality
        quality.configure(work)
        check_title(work/'xcode/Gen/dm/launcher.json', tid)
        project=work/'xcode/DmIOS.xcodeproj'
        schemes=list(project.glob('xcshareddata/xcschemes/*.xcscheme'))
        scheme=next((s.stem for s in schemes if tid in s.stem.upper()),None)
        if not scheme and len(schemes)==1: scheme=schemes[0].stem
        if not scheme: raise ValueError('Cannot identify the game scheme in '+str(project))
        derived=work/'xcode-derived-data'
        run('xcodebuild','-quiet','-project',project,'-scheme',scheme,'-configuration','Release','-destination','generic/platform=iOS','-derivedDataPath',derived,'-allowProvisioningUpdates','PRODUCT_BUNDLE_IDENTIFIER='+bundle,'build')
        app=derived/'Build/Products/Release-iphoneos/DmIOS.app'
        run('codesign','--verify','--strict',app)
        if plistlib.loads((app/'Info.plist').read_bytes())['CFBundleIdentifier']!=bundle: raise ValueError('Bundle ID mismatch')
        check_title(app/'dm/launcher.json', tid)
        env=work/'xcode/Gen/resources.env'
        if not env.exists(): raise ValueError('Missing game resources manifest.')
        if '--build-only' in sys.argv: stage('Signed app ready'); return
        for label,args in [('Installing app',['xcrun','devicectl','device','install','app','--device',device,'--timeout','180',app]),('Transferring game data',['bash','scripts/push_romfs.sh',device,bundle,env])]:
            if quick and label.startswith('Transferring'): break
            for attempt in range(3):
                stage('Waiting for your iPhone • Wi-Fi or USB')
                while not connected(): time.sleep(5)
                if label.startswith('Installing'):
                    while True:
                        check=sp.run(['xcrun','devicectl','device','info','processes','--device',device,'--timeout','8'],capture_output=True,text=True)
                        if check.returncode==0 and 'DmIOS.app/DmIOS' not in check.stdout: break
                        stage('Unlock iPhone and close running NX games')
                        time.sleep(8)
                stage(f'{label} • {tid}')
                try: run(*args);break
                except sp.CalledProcessError:
                    if attempt==2: raise
                    stage('Retrying • keep your iPhone unlocked')
                    time.sleep(12)
        stage('Installed on iPhone')
if __name__=='__main__':
    try: main()
    except Exception as e: print('Error:',e);sys.exit(1)
