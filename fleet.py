"""Catálogos independientes. Solo versiones estables ya admitidas por Boxer."""
from pathlib import Path
import json,sys,os,re,subprocess,difflib,hashlib
from builder import HAL,patch
from catalog import number

models='tx12 tx12mk2 zorro pocket mt12 t12max'.split()
def entries(m):
    f=Path(m,'catalog.json')
    return json.loads(f.read_text()) if f.exists() else []
def pending():
    for entry in sorted(entries('.'),key=lambda p:number(p['tag']),reverse=True):
        t=entry['tag']
        if entry['model']!='boxer' or number(t)<(2,12,6) or not re.fullmatch('[0-9a-f]{40}',entry['commit']): continue
        todo=[m for m in models if not any(p['tag']==t for p in entries(m))]
        if todo: return t,entry['commit'],todo
    return '', '', []
def profile(b,m,t,sha):
    if not 32768<len(b)<1048576: raise ValueError('size')
    v=re.match(rb'edgetx-'+m.encode()+rb'-((?:pre-)?2\.\d+\.\d+) ',b[0x8190:])
    if not v or v[1].decode().removeprefix('pre-')!=t[1:]: raise ValueError(('header',b[0x8190:0x81c0]))
    head=b'SPS\0\x80\x40'
    a=b.index(head)+6
    if b.count(head)!=1 or a<32768 or b[a+1024:a+1030]!=b'SPE\0\x1b\x1c': raise ValueError('splash')
    s=a+1140
    if b[s-2:s]!=bytes([42,47]) or s+252>len(b) or any(x&128 for x in b[s+210:s+252]): raise ValueError('sleep')
    if b.count((0x08000000+s-2).to_bytes(4,'little'))!=1: raise ValueError('sleep reference')
    return dict(model=m,tag=t,version=v[1].decode(),sha=hashlib.sha256(b).hexdigest(),size=len(b),offsets=[a,s],commit=sha,builder=os.environ['GITHUB_SHA'],status='built')
def build(m,t,sha):
    src=Path('edgetx')
    def git(*args):return subprocess.check_output(['git',*args],cwd=src,text=True).strip()
    if git('rev-parse','HEAD')!=sha or git('rev-parse',t+'^{commit}')!=sha or git('status','--porcelain'): raise ValueError('source')
    f=src/HAL
    boxer=patch(f.read_text())
    key='// NEBULA_BOXER SSD1309\n#if defined(RADIO_BOXER)'
    if boxer.count(key)!=1: raise ValueError('patch')
    new=boxer.replace(key,key.replace('BOXER',m.upper()))+f"""
#if !defined(RADIO_{m.upper()}) || !defined(OLED_SCREEN) || !defined(SSD1309_LCD) || !defined(LCD_VERTICAL_INVERT) || defined(LCD_HORIZONTAL_INVERT) || defined(OLED_VCC_CS)
#error "Check OLED target and orientation"
#endif
"""
    f.write_text(new)
    d=Path('dist'); d.mkdir()
    (d/(m+'.patch')).write_text(''.join(difflib.unified_diff(boxer.splitlines(True),new.splitlines(True),'a/'+str(HAL),'b/'+str(HAL))))
    if m in ('mt12','t12max'):
        board=HAL.with_name('board.h')
        old=(src/board).read_text()
        block="""#if defined(RADIO_MT12)
#define LCD_BRIGHTNESS_DEFAULT          50
#elif defined(RADIO_T12MAX)
#define LCD_BRIGHTNESS_DEFAULT          30
#endif"""
        if old.count(block)!=1: raise ValueError('Review LCD brightness settings')
        fixed=old.replace(block,'#if !defined(OLED_SCREEN)\n'+block+'\n#endif')
        (src/board).write_text(fixed)
        with (d/(m+'.patch')).open('a') as fp:
            fp.writelines(difflib.unified_diff(old.splitlines(True),fixed.splitlines(True),'a/'+str(board),'b/'+str(board)))
    subprocess.run(['cmake','-S' ,'edgetx','-B','build','-DPCB=X7','-DPCBREV='+m.upper()],check=True)
    subprocess.run(['cmake','--build','build','--target','firmware','--parallel','4'],check=True)
    b=Path('build/arm-none-eabi/firmware.bin').read_bytes()
    print(profile(b,m,t,sha))
    (d/(m+'.bin')).write_bytes(b)
def publish(t,sha,todo):
    for m in todo:
        d=Path('incoming','oled-'+m)
        if not d.exists():continue
        b=(d/(m+'.bin')).read_bytes()
        p=profile(b,m,t,sha)
        diff=(d/(m+'.patch')).read_text()
        if 'RADIO_'+m.upper() not in diff:raise ValueError('patch')
        dest=Path(m,t);dest.mkdir(parents=True)
        (dest/(m+'.bin')).write_bytes(b)
        (dest/(m+'.patch')).write_text(diff)
        (dest/'profile.json').write_text(json.dumps(p,indent=2)+'\n')
        rows=sorted(entries(m)+[p],key=lambda x:number(x['tag']),reverse=True)
        Path(m,'catalog.json').write_text(json.dumps(rows,indent=2)+'\n')
        subprocess.run(['git','add',m],check=True)
if __name__=='__main__':
    t,sha,todo=pending()
    if sys.argv[1]=='detect':
        with open(os.environ['GITHUB_OUTPUT'],'a') as f:
            print('tag='+t,file=f); print('models='+json.dumps(todo),file=f)
    elif sys.argv[1]=='build' and sys.argv[2] in todo:build(sys.argv[2],t,sha)
    elif sys.argv[1]=='publish' and t:publish(t,sha,todo)
    else:raise ValueError('target')
