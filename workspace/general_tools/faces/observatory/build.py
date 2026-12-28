# Last updated: 2026-12-28 22:34:42
# @nova: Assemble Observatory offline from a checked guide and its reviewed source inventory.
"""Build from the Git edition or the private guide. Output always stays outside tracked source."""
from pathlib import Path
import argparse,base64,gzip,hashlib,json,os,re,subprocess,tempfile
HERE=Path(__file__).resolve().parent
REV='8edc2c3746331e7bf0a3768ee83aaf52584f340e'
GUIDE='02 - Nova - Play offline.html'
GUIDE_HASH={'94b4c5ba0533bc3a267187c528e03cdea75fbd87c6396db07c27c1183879ef48',
            'c925fb445178a932ddacdb69f74d04a112350d905bc9bfd84d87d0d050673d08'}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def inventory_source(doc,repo):
    """Use only the exact, pre-reviewed text manifest embedded in the audited guide."""
    decoder=json.JSONDecoder()
    inventory=decoder.raw_decode(doc.split('const deep3=',1)[1])[0]
    keys=sorted(k for k,v in inventory.items() if v.get('lines'))
    roots={'AGENTS.md','.gitignore','.aignore','.gitattributes'}
    if len(keys)!=587 or any((k not in roots and not k.startswith('workspace/')) or '\n' in k or '..' in k.split('/') for k in keys):
        raise ValueError('Unexpected source list')
    bundle={}
    with subprocess.Popen(['git','cat-file','--batch'],cwd=repo,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as git:
        for k in keys:
            git.stdin.write((REV+':'+k+'\n').encode('utf8'))
            git.stdin.flush()
            header=git.stdout.readline().split()
            if len(header)!=3 or header[1]!=b'blob':
                raise ValueError('Missing pinned source for '+k)
            data=git.stdout.read(int(header[2]))
            if git.stdout.read(1)!=b'\n':raise ValueError('Truncated source')
            data=data.decode('utf-8-sig').replace('\r\n','\n').replace('\r','\n').encode('utf8')
            bundle[k]={'raw':base64.b64encode(gzip.compress(data,mtime=0)).decode()}
        git.stdin.close()
    return json.dumps(bundle,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')

def compose_desk(page,code,snaps):
    """Use isolated guide documents to keep each panel's scroll, decisions and unsent text intact."""
    page=page.replace('function navigate(page,reset=true){','function navigate(page,reset=true){\nif(deskTarget(page))return;')
    page=page.replace('function orbitObs(){',"function orbitObs(){\n if(cur!=='atlas')tellDesk('context',{node:contextObs()[0]});")
    page=page.replace("navigate('home');\n</script>",code('inside-desk.js')+'\n</script>')
    page=page.replace("if(cur!=='map')navigate('map');else refresh('map');","if(cur!=='map'){if(deskTarget('map'))return;navigate('map')}else refresh('map');")
    page=page.replace("if(brief===0&&modal.open&&$('#studio'))delete drafts[brief];navigate('team');", "if(brief===0&&modal.open&&$('#studio'))delete drafts[brief];if(deskTarget('team')){closeDialog();return}navigate('team');")
    page=page.replace(".teamBrief').scrollIntoView", ".teamBrief')?.scrollIntoView")
    page=page.replace("function sideLiveObs(){", """function sideLiveObs(){
 if(!obs.linked)return '<div class="obsInside"><h2>Connect NovaChat</h2><p>Open the conversation window to connect. Atlas follows new events here.</p>'+obsButton('Open NovaChat','connect','btn mainBtn')+'</div>';""")
    page=page.replace('function renderChatObs(){','function renderChatObs(){if(typeof deskId!=="undefined")return;')
    page=page.replace("obs.mode==='live'?chatObs():''","obs.mode==='live'?obsButton('Open NovaChat','connect','btn mainBtn'):''")
    page=page.replace('</style>','header,#orbit,footer{display:none!important}#main.shell{padding-block:16px 64px;width:min(1190px,94%)}.atlasHead .eyebrowObs{display:none}.atlasHead h1{font-size:34px}.rightObs>.mainBtn{margin:14px}.home .heroObs{min-height:0}html{scroll-padding-top:16px}</style>',1)
    data=json.JSONDecoder().raw_decode(page.split(',blobs3=',1)[1])[0]
    docs={k:data['workspace/Orient/'+name+'.md']['raw'] for k,name in [('start','README'),('architecture','ARCHITECTURE'),('operations','OPERATIONS')]}
    library=json.dumps({'html':page,'docs':docs,'paths':[*data,*json.loads(snaps)],'studio':',media=true;' in page},ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    scripts='\n'.join(code(k) for k in ['sky.js','signals.js','desk.js','source-panel.js','atlas-live.js','panels.js'])
    return code('desk.html').replace('@@DESKSTYLE@@',code('desk.css')+'\n'+code('source-panel.css')+'\n'+code('atlas-live.css')).replace('@@DESKCODE@@',scripts).replace('@@SOURCE@@',library)

def build(guide,repo,out,in_desktop=True):
    src=guide.read_bytes().replace(b'\r\n',b'\n')
    if sha(src) not in GUIDE_HASH:
        raise ValueError('Guide changed. Review the source allowlist and navigation before rebuilding.')
    page=src.decode('utf8')
    def patch(a,b):
        nonlocal page
        if page.count(a)!=1:raise ValueError('Build anchor changed: '+a[:52])
        page=page.replace(a,b)
    def code(name):
        return (HERE/name).read_text(encoding='utf8')
    if ',blobs3={};' in page:
        patch(',blobs3={};',',blobs3='+inventory_source(page,repo)+';')
        patch('Source text and private links are packaged only in the private Drive edition.',
              '587 source snapshots from the reviewed Git tree are included. The private edition also has Drive links.')
        patch('Git 8edc2c3746 · no matching export','Git snapshot · 8edc2c3746')
    patch('Interactive offline guide to Nova architecture, readiness, traces and project history.',
          'Observatory, a portable atlas and optional local NovaChat client for Project Nova.')
    page=re.sub('<title>.*?</title>','<title>Observatory · Project Nova</title>',page,count=1)
    from catalogue import attach
    files,details,snaps=attach(HERE)
    patch('const listKeys=','Object.assign(catalog,'+files+');\nconst listKeys=')
    patch('const incoming3={};','Object.assign(deep3,'+details+');Object.assign(blobs3,'+snaps+');\nconst incoming3={};')
    patch('let why=m.why||','let why=m.roleObs||m.why||')
    patch("const header=mirror?", "const header=r.obs?'Observatory · included at build time':mirror?")
    patch("const b=blobs3[k];return b?", "const b=blobs3[k];return b?.obs?'Observatory source':b?")
    num=len(json.loads(snaps))
    patch("Read 587 files offline.", f"Read 587 reference files and {num} Observatory files offline.")
    if '587 source snapshots from the reviewed Git tree are included.' in page:
        patch("587 source snapshots from the reviewed Git tree are included.", f"587 Git snapshots and {num} Observatory files are included.")
    patch('</style>',code('observatory.css')+'\n</style>')
    patch('aria-label="Nova home"','aria-label="Observatory home"')
    patch('</svg>NOVA</button>','</svg>OBSERVATORY</button>')
    patch('Guide chapters','Observatory')
    patch('<div class="actions"><button id="focus"', '<div class="actions"><button id="obsLink" data-ob="connection">Offline</button><button id="focus"')
    patch('<main id="main"', '<div id="orbit"></div><main id="main"')
    patch('This guide runs offline and has no connection to a live Nova.',
          'The reference is frozen at the reviewed commit. Open Observatory.cmd on this PC to connect NovaChat. Live receipts never modify this snapshot.')
    patch("chapters={home:'Overview',walk:'Workflows',map:'Files',baseline:'Readiness',past:'Timeline',future:'Next moves',team:'The trio',...(media?{studio:'Studio'}:{})}",
          "chapters={home:'Home',atlas:'Atlas',walk:'Workflows',map:'Files',past:'Chronicle',team:'Workshop'}")
    patch(".map(([k,v])=>go(k,v,'tab')).join('');",".map(([k,v])=>go(k,v,'tab')).join('')+btn('More '+ic('down',14),'data-ob=\"more\"','tab moreObs');")
    patch('home:landing,walk,past:timeline','home:observatoryHome,atlas:atlasView,walk,past:timeline')
    patch('stopWalk();stopMedia();closeDialog();cur=page;','if(cur!==page)beforeObs(page);stopWalk();stopMedia();closeDialog();cur=page;')
    patch('hydrate();if(page==="walk")centerSteps();','hydrate();if(page==="walk")centerSteps();mountObs();')
    patch('root.innerHTML=walk();window.scrollTo(0,y);centerSteps()','root.innerHTML=walk();window.scrollTo(0,y);centerSteps();orbitObs()')
    patch("L:'Live',P:'Partial',N:'Planned'","L:'Wired',P:'Partial',N:'Planned'")
    page=page.replace('Live means code is wired in at the checked revision','Wired means the code path exists at the checked revision')
    page=page.replace("v+' · L'+n]", "v+(n?' · L'+n:'')]")
    page=page.replace("a.type==='Test'?k.includes(", "a.roleObs&&a.type==='Test'?'Development test':a.type==='Test'?k.includes(")
    page=page.replace("navigate('home');\n</script>",code('sky.js')+'\n'+code('signals.js')+'\n'+code('observatory.js')+'\n'+code('controls.js')+"\nnavigate('home');\n</script>")
    if 'function atlasView(' not in page:raise ValueError('Missing app')
    if in_desktop:
        page=compose_desk(page,code,snaps)
    out.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.NamedTemporaryFile('wb',dir=out.parent,delete=False,suffix='.tmp') as f:
        f.write(page.encode('utf8'))
    os.replace(f.name,out)
    print(out, out.stat().st_size, sha(out.read_bytes()))

if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--repo',type=Path,default=HERE.parents[3])
    args.add_argument('--private-guide',type=Path)
    args.add_argument('--guide-only',action='store_true',help='Render the original reference layout for regression checks')
    args.add_argument('--output',type=Path,default=HERE/'Temp'/'Observatory.html')
    opt=args.parse_args()
    if opt.output.name!='Observatory.html':raise ValueError('Use a separate Observatory.html')
    build(opt.private_guide or opt.repo/'workspace/Orient/Architecture'/GUIDE,opt.repo,opt.output,not opt.guide_only)
