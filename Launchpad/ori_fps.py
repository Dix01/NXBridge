import json
def configure(work):
    gen=work/'xcode/Gen'
    path=gen/'dm/launcher.json'
    obj=json.loads(path.read_text())
    if obj['game']!='01008DD013200000':return
    src=gen/'src/gfx__nvn__hle_nvn.c'
    old=src.read_text()
    key='!dm_fps_lock_engine() && display_mode()'
    new=old.replace(key,'!dm_fps_lock_engine() && (display_mode() || g_present_cap == 30)')
    if new!=old:
        temp=src.with_suffix('.tmp')
        temp.write_text(new)
        temp.replace(src)
    elif 'display_mode() || g_present_cap == 30' not in old: raise ValueError('Check NVN pacing implementation')
    obj['settings']=[dict(env='DM_FPS_TARGET',section='Game',kind='choice',label='Frame rate',note='30 fps saves power. 60 fps uses the original game timing.',default='60',level='basic',options=[['30','30 fps'],['60','60 fps']])]+[s for s in obj['settings'] if s['env']!='DM_FPS_TARGET']
    path.write_text(json.dumps(obj,indent=1))
