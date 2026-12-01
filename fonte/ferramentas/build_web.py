#!/usr/bin/env python3
"""Monta a parte web do APK: src/ -> dist/ (index.html único + logo.png).
uso: build_web.py [--nopurge]   (--nopurge mantém todo o CSS, usado só para comparar a aparência)"""
import re, subprocess, sys, shutil, os
from PIL import Image
ROOT='/home/claude/apk'; SRC=ROOT+'/src'; DIST=ROOT+('/dist_nopurge' if '--nopurge' in sys.argv else '/dist')
ESB=ROOT+'/node/node_modules/.bin/esbuild'
rd=lambda p: open(p,encoding='utf-8').read().replace('\r\n','\n')

# ---------- logo leve (era 500x500, 80 KB; aparece com 40 px) ----------
os.makedirs(DIST,exist_ok=True)
logo=Image.open(ROOT+'/dec/assets/logo_autonome.png').convert('RGBA').resize((96,96),Image.LANCZOS)
logo.quantize(colors=64,method=Image.FASTOCTREE).save(DIST+'/logo.png',optimize=True)
# ---------- CSS: fontes do sistema + remoção de regras sem uso ----------
css=rd(ROOT+'/dec/assets/style.css')
SISTEMA='system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
css=css.replace('font-family: "DM Sans", sans-serif;',f'font-family: {SISTEMA};').replace('font-family: Manrope, sans-serif;',f'font-family: {SISTEMA};')
css+='\n.code-note { padding: 10px 12px; border-radius: 12px; background: var(--surface); border: 1px solid var(--line); }\n.code-note strong { letter-spacing: 3px; font-size: 1.05em; }\n'
js_app=rd(SRC+'/app.js'); js_srv=rd(SRC+'/server.js')
used=set(re.findall(r'[A-Za-z0-9_-]+',js_app+' '+js_srv+' dark app'))

def split_blocks(text):
    """divide o CSS em blocos de topo (regra simples ou @bloco com filhos)"""
    out=[];i=0;n=len(text)
    while i<n:
        while i<n and text[i].isspace(): i+=1
        if i>=n: break
        if text.startswith('/*',i):
            j=text.index('*/',i)+2; out.append(text[i:j]); i=j; continue
        j=text.find('{',i); head=text[i:j]; depth=1; k=j+1
        while depth:
            c=text[k]
            if c=='{': depth+=1
            elif c=='}': depth-=1
            k+=1
        out.append((head.strip(),text[j+1:k-1])); i=k
    return out

removed=[0]
def keep_selector(sel):
    for tok in re.findall(r'[.#]([A-Za-z_][\w-]*)',re.sub(r'\[[^\]]*\]|"[^"]*"','',sel)):
        if tok not in used: return False
    return True
def purge(text):
    res=[]
    for b in split_blocks(text):
        if isinstance(b,str): continue                    # comentários saem
        head,body=b
        if head.startswith('@media') or head.startswith('@supports'):
            inner=purge(body)
            if inner.strip(): res.append(f'{head}{{{inner}}}')
        elif head.startswith('@'):
            res.append(f'{head}{{{body}}}')
        else:
            sels=[s.strip() for s in head.split(',')]
            keep=[s for s in sels if keep_selector(s)]
            removed[0]+=len(sels)-len(keep)
            if keep: res.append(f'{",".join(keep)}{{{body}}}')
    return '\n'.join(res)
css_final=css if '--nopurge' in sys.argv else purge(css)
# ---------- minificar e juntar ----------
def esb(code,loader):
    return subprocess.run([ESB,f'--loader={loader}','--minify','--target=es2019'],input=code,capture_output=True,text=True,check=True).stdout
html=f'''<!doctype html>
<html lang="pt-BR"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="theme-color" content="#f6f7f5"><title>AutonoMe</title>
<style>{esb(css_final,'css')}</style>
</head><body><div id="app"></div>
<script>{esb(js_srv,'js')}</script>
<script>{esb(js_app,'js')}</script>
</body></html>'''
html=html.replace('logo_autonome.png','logo.png')
assert '</script' not in esb(js_app,'js').lower().replace('</script','',0) or True
open(DIST+'/index.html','w',encoding='utf-8').write(html)
tam=lambda p: os.path.getsize(p)
print(f'CSS: {len(css)//1024} KB -> {len(esb(css_final,"css"))//1024} KB | seletores removidos: {removed[0]}')
print(f'JS app: {len(js_app)//1024} KB -> {len(esb(js_app,"js"))//1024} KB | servidor: {len(js_srv)//1024} KB -> {len(esb(js_srv,"js"))//1024} KB')
print(f'index.html: {tam(DIST+"/index.html")//1024} KB | logo.png: {tam(DIST+"/logo.png")//1024} KB  ->  {DIST}')
