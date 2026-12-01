import os,re,glob,shutil,sys
os.chdir('/home/claude/apk/proj2')
def rd(p):
    try: return open(p,encoding='utf-8').read()
    except UnicodeDecodeError: return None
for d in ('smali','smali_classes2'):
    os.makedirs(f'{d}/br/com/autonome/offline',exist_ok=True)
    for f in glob.glob(f'{d}/br/com/autonome/app/*'): os.rename(f, f.replace('/app/','/offline/'))
    os.rmdir(f'{d}/br/com/autonome/app')
alvos=glob.glob('smali*/**/*.smali',recursive=True)+glob.glob('res/**/*.xml',recursive=True)+['AndroidManifest.xml','apktool.yml']
for p in alvos:
    t=rd(p)
    if t is None: continue
    n=t.replace('br/com/autonome/app','br/com/autonome/offline').replace('br.com.autonome.app','br.com.autonome.offline')
    if n!=t: open(p,'w',encoding='utf-8').write(n)
p='smali_classes2/br/com/autonome/offline/MainActivity.smali'
s=open(p,encoding='utf-8').read().replace('\r\n','\n')
for old,new in [('const-string v2, "https://autonome-u6rw.onrender.com/"','const-string v2, ""'),
                ('new-instance v2, Landroid/webkit/WebViewClient;','new-instance v2, Lbr/com/autonome/offline/MainActivity$2;'),
                ('invoke-direct {v2}, Landroid/webkit/WebViewClient;-><init>()V','invoke-direct {v2}, Lbr/com/autonome/offline/MainActivity$2;-><init>()V')]:
    assert s.count(old)==1,old; s=s.replace(old,new)
open(p,'w',encoding='utf-8').write(s)
shutil.copy('/home/claude/apk/MainActivity_2.smali','smali_classes2/br/com/autonome/offline/MainActivity$2.smali')
m=open('AndroidManifest.xml',encoding='utf-8').read(); assert ' android:debuggable="true"' in m
m=m.replace(' android:debuggable="true"','')
assert 'usesCleartextTraffic' not in m
m=m.replace('<application ','<application android:usesCleartextTraffic="true" ',1)
open('AndroidManifest.xml','w',encoding='utf-8').write(m)
y=open('apktool.yml',encoding='utf-8').read()
y=re.sub(r'versionCode: \S+','versionCode: 8',y); y=re.sub(r'versionName: \S+','versionName: 2.1.0',y); y=re.sub(r'apkFileName: .*','apkFileName: AutonoMe.apk',y)
open('apktool.yml','w',encoding='utf-8').write(y)
for f in glob.glob('assets/*'): os.remove(f)
shutil.copy('/home/claude/apk/dist/index.html','assets/index.html'); shutil.copy('/home/claude/apk/dist/logo.png','assets/logo.png')
print('projeto preparado; assets:',[(f,os.path.getsize('assets/'+f)) for f in sorted(os.listdir('assets'))])
