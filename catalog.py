"""Detector y publicación. No ejecuta código de los artefactos."""
import json, os, re, sys, shutil, hashlib, subprocess
from pathlib import Path
from builder import profile
def number(tag):
    if not re.fullmatch(r'v[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}', tag):
        return (0,0,0)
    return tuple(map(int,tag[1:].split('.')))
def missing(releases, entries):
    seen={p['tag'] for p in entries}
    tags={r['tag_name'] for r in releases if not r['prerelease'] and not r['draft']}
    return sorted([t for t in tags-seen if number(t)>=(2,12,6)],key=number,reverse=True)
def publish(tag,entries):
    d=Path('dist')
    p=json.loads((d/'profile.json').read_text())
    b=(d/'boxer.bin').read_bytes()
    expected=profile(b)
    if (number(tag)<(2,12,6) or tag!=p['tag'] or p['model']!='boxer' or
        p['status']!='experimental' or p['builder']!=os.environ['GITHUB_SHA'] or
        not re.fullmatch('[0-9a-f]{40}',p['commit']) or
        expected['version'].removeprefix('pre-')!=tag[1:] or
        any(p[k]!=v for k,v in expected.items()) or
        not (d/'sources.tar.gz').stat().st_size):
        raise ValueError('Paquete rechazado')
    if any(x['tag']==tag for x in entries): raise ValueError('Ya existe')
    target=Path('boxer')/tag
    target.mkdir(parents=True)
    for name in ['boxer.bin','boxer.patch','profile.json']:
        shutil.copyfile(d/name,target/name)
    entries.append(p)
    Path('catalog.json').write_text(json.dumps(sorted(entries,key=lambda p:number(p['tag']),reverse=True),indent=2)+'\n')
if __name__=='__main__':
    entries=json.loads(Path('catalog.json').read_text())
    if sys.argv[1]=='detect':
        releases=json.load(sys.stdin)
        tags=missing(releases,entries)
        print('Pendientes:',tags)
        requested=os.getenv('REQUEST','')
        if requested:
            if requested not in tags: raise ValueError('Tag no estable, ausente o ya publicado')
            tags=[requested]
        with open(os.environ['GITHUB_OUTPUT'],'a') as f:
            print('tag='+(tags[0] if tags else ''),file=f)
    elif sys.argv[1]=='publish':
        publish(sys.argv[2],entries)
