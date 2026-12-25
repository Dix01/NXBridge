import json, subprocess as sp, re
from pathlib import Path
def fallback(src,tid):
    for name in ('icon.png','icon.jpg','icon.jpeg','AppIcon.png'):
        if (src/name).is_file(): return ['--fallback-icon',str(src/name)]
    try:
        cache=Path(__file__).parent/'Icons'
        cache.mkdir(exist_ok=True)
        path=cache/(tid+'.jpg')
        if not path.exists():
            if not Path(__file__).with_name('icons.json').exists(): return []
            url=json.loads(Path(__file__).with_name('icons.json').read_text()).get(tid,'')
            if not re.fullmatch(r'https://img-eshop\.cdn\.nintendo\.net/i/[a-fA-F0-9]+\.jpg',url): return []
            temp=path.with_suffix('.part')
            sp.run(['curl','-fsS','--max-time','15','--max-filesize','8000000',url,'-o',temp],check=True)
            if 'format: jpeg' not in sp.check_output(['sips','-g','format',temp],text=True): return []
            temp.replace(path)
        print('Game artwork available:',path)
        return ['--fallback-icon',str(path)]
    except Exception as e:
        print('Artwork unavailable:',e)
        return []
