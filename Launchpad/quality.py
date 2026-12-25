import json,os
def configure(work):
    paths=list((work/'xcode/Gen/dm').rglob('launcher.json'))
    if not paths:raise ValueError("Missing launcher settings")
    for path in paths:
        data=json.loads(path.read_text())
        rows=[s for s in data['settings'] if s['env']!='DM_BRIDGE_FULL']
        for s in rows:
            v={'DM_FPS_TARGET':os.getenv('NX_RATE'),'DM_SHOW_FPS':os.getenv('NX_COUNTER'),'DM_HDR':os.getenv('NX_HDR')}.get(s['env'])
            if v in [a[0] for a in s.get('options',[])] or (s['kind']=='toggle' and v in ['0','1']):s['default']=v
        rows.insert(0,dict(env='DM_BRIDGE_FULL',section='Game',kind='toggle',level='basic',label='Full resolution',note='Uses Docked mode and MetalFX where available. Internal detail varies by game. Turn off for manual controls. Restart after changes.',default=os.getenv('NX_FULL','1'),on='1',off='0'))
        data['settings']=rows
        path.write_text(json.dumps(data,indent=1))
