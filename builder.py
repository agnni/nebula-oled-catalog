"""Crea una copia del editor vinculada al firmware recién compilado."""
import os, hashlib, re, json, sys, subprocess, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parent
HAL = Path("radio/src/targets/taranis/hal.h")
def patch(text):
    if "NEBULA_BOXER" in text:
        raise ValueError("El parche ya está aplicado")
    def find(name):
        hits=list(re.finditer(r"^[ \t]*#\s*define[ \t]+"+name+r"\b",text,re.M))
        if len(hits)!=1:
            raise ValueError("Revisar definición de "+name)
        return hits[0].start()
    oled,ssd,vertical=[find(x) for x in ("OLED_SCREEN","SSD1309_LCD","LCD_VERTICAL_INVERT")]
    pos=min(oled,ssd)
    lines=text[:pos].splitlines(keepends=True)
    while lines and not re.match(r"\s*#\s*if(?:def)?\b",lines[-1]):
        lines.pop()
    if not lines or "RADIO_" not in text[sum(map(len,lines[:-1])):pos]:
        raise ValueError("No se reconoce el bloque OLED")
    idx=sum(map(len,lines[:-1]))
    if re.search(r"\b(?:SSD1309_LCD|OLED_SCREEN)\b",text[:idx]):
        raise ValueError("Revisar el orden de las definiciones")
    insertion="""// NEBULA_BOXER SSD1309
#if defined(RADIO_BOXER)
  #define OLED_SCREEN
  #define SSD1309_LCD
#endif

"""
    return text[:idx]+insertion+text[idx:]+"""
#if defined(RADIO_BOXER)
  #if !defined(OLED_SCREEN) || !defined(SSD1309_LCD) || !defined(LCD_VERTICAL_INVERT) || defined(LCD_HORIZONTAL_INVERT) || defined(OLED_VCC_CS)
    #error "Revisar orientacion y controlador Boxer OLED"
  #endif
#endif
"""
def profile(b):
    if not 32768<len(b)<1048576:
        raise ValueError("Tamaño no admitido")
    v=re.match(rb'edgetx-boxer-((?:pre-)?2\.\d+\.\d+) ',b[0x8190:])
    if not v: raise ValueError("La cabecera no corresponde a Boxer")
    head=b'SPS\0\x80\x40'
    if b.count(head)!=1: raise ValueError("Splash ambiguo")
    a=b.index(head)+6
    if a<32768 or b[a+1024:a+1030]!=b'SPE\0\x1b\x1c':
        raise ValueError("Estructura de splash desconocida")
    s=a+1024+4+2+27*4+2
    if b[s-2:s]!=bytes([42,47]) or s+252>len(b) or any(x&128 for x in b[s+210:s+252]):
        raise ValueError("Sleep incompatible")
    if b.count((0x08000000+s-2).to_bytes(4,'little'))!=1:
        raise ValueError("No hay referencia única a sleep")
    return dict(version=v[1].decode(),sha=hashlib.sha256(b).hexdigest(),size=len(b),offsets=[a,s])
def run(src,tag):
    if not re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+',tag): raise ValueError("Tag inválido")
    def git(*args):
        return subprocess.check_output(['git',*args],cwd=src,text=True).strip()
    commit=git('rev-parse','HEAD')
    if git('rev-parse',tag+'^{commit}')!=commit or git('status','--porcelain'):
        raise ValueError("Se requiere una copia limpia del tag")
    hal=src/HAL
    before=hal.read_bytes()
    out=ROOT/'dist'
    if out.exists(): raise ValueError("Mueve dist antes de repetir")
    build=src/'build-nebula'
    build.mkdir()
    try:
        hal.write_text(patch(before.decode()))
        diff=git('diff','--',str(HAL))
        print(diff,flush=True)
        out.mkdir()
        subprocess.run(['tar','--exclude=.git','--exclude=build-nebula','-czf',str(out/'sources.tar.gz'),'-C',str(src),'.'],check=True)
        subprocess.run(['cmake','-S',str(src),'-B',str(build),'-DPCB=X7','-DPCBREV=BOXER'],check=True)
        subprocess.run(['cmake','--build',str(build),'--target','firmware','--parallel','4'],check=True)
        b=(build/'arm-none-eabi/firmware.bin').read_bytes()
        p=profile(b)
        if p['version'].removeprefix('pre-')!=tag[1:]:
            raise ValueError('El binario no corresponde al tag')
        p.update(tag=tag,commit=commit,builder=os.environ['GITHUB_SHA'],model='boxer',status='experimental')
        (out/'profile.json').write_text(json.dumps(p,indent=2))
        (out/'boxer.bin').write_bytes(b)
        print(p)
        (out/'boxer.patch').write_text(diff+'\n')
    finally:
        hal.write_bytes(before)
if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(),sys.argv[2])
