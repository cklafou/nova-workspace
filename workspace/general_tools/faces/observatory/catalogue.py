# @nova: Attach explanations, relationships and verified line anchors for Observatory's own files.
import base64,gzip,json
ROOT='workspace/general_tools/faces/observatory/'
W='workspace/Observatory.cmd'
EVENTS='workspace/general_tools/faces/nova_chat/response_events.py'
# Each step must still resolve to a line in the shipping file.
PARTS={
 'Observatory.cmd':('Launch','Open Observatory without starting the model.',
 'The launcher changes into the application folder, builds a local page and opens it only on success. Its output is ignored by Git and Drive.',
 [('Choose folder','pushd '),('Build','python -B'),('Open','start ""')],['build.py']),
 'build.py':('Code','Create a single HTML file from the guide, Atlas and the source inventory.',
 'The builder accepts known guide hashes and reads a fixed list of historical Git blobs. It writes the finished page through a temporary file so an interrupted build leaves the previous version usable.',
 [('Check inputs','def build('),('Verify','if sha(src)'),('Attach sources','if \',blobs3='),('Publish locally','os.replace(')],['catalogue.py','observatory.css','sky.js','signals.js','observatory.js','controls.js']),
 'catalogue.py':('Code','Connect this app to its own file explorer.',
 'Each description has a set of source anchors. A missing anchor fails the build so a code change cannot silently leave the diagram pointing at the wrong statement.',
 [('Describe','PARTS={'),('Resolve','def attach('),('Check','if not found:'),('Package','snapshots[key]')],['build.py']),
 'observatory.js':('Code','Arrange the home screen, fixed Atlas nodes and selected steps.',
 'The map uses a stable position for each component. Receipt order is drawn separately from the permanent connections. The inspector opens reviewed source anchors and related tests.',
 [('Map','const obsNodes='),('Example','function sampleObs('),('Locate','function contextObs('),('Draw','function mapObs('),('Inspect','function inspectorObs(')],['signals.js','sky.js','controls.js']),
 'controls.js':('Code','Handle Atlas playback, navigation and the opt-in local connection.',
 'The socket listens only after you choose Connect. A frozen view holds a copy of the current sequence. The active session continues to receive messages until you disconnect.',
 [('Connect','function connectObs('),('Receive','ws.onmessage='),('Check','!signalsObs.accept(d)'),('Display','if(obs.frozen){renderChatObs()')],['signals.js','observatory.js']),
 'signals.js':('Code','Turn a NovaChat receipt into one or more steps on the map.',
 'The event reader checks conversation, turn and revision before labeling a verdict. It rejects duplicate delivery, unrelated events and older contexts. Chat text stays separate from the playback list.',
 [('Receive','accept(d){'),('Filter','if(d.conversation_id'),('Match','const run='),('Check','this.audit(d);'),('Deliver',"this.record('delivered'")], [EVENTS]),
 'sky.js':('Code','Draw the planet, crescent moon, stars and route illustrations.',
 'A fixed seed gives the scene the same dust lanes every visit. Home reuses the canvas after the first render. The artwork requires no downloaded image.',
 [('Set seed','let seed='),('Dust','function clouds('),('Horizon','const alt='),('Moon','const mx=')],[]),
 'observatory.css':('Resource','Set the visual language and adapt the layout to small screens.',
 'The responsive rules stack the map, inspector and conversation on phones. Motion preferences also apply to the path between receipts.',
 [('Palette',':root{'),('Navigation','#orbit{height:'),('Map','.obsSystem{position:'),('Compact','@media(max-width:660px)')],[]),
 'test_signals.cjs':('Test','Check isolation, revision races and delivery without opening a network connection.',
 'These invented events test whether unrelated sessions, repeated segments or an old approval can create a misleading trace.',
 [('Prepare','const feed='),('Revise',"assert.equal(last().step,'apply'"),('Reject stale',"assert.equal(feed.events.at(-2).step"),('Bound memory','id<=192')],['signals.js']),
 'test_ui.py':('Test','Exercise the interface in a browser with networking disabled.',
 'This browser test checks source jumps, replay choices and narrow screens. It cannot demonstrate a real model response.',
 [('Browser','with sync_playwright'),('Replay',"a('case-queue')"),('Source',"click('.obsPath"),('Return',"a('resume')")],['observatory.js','controls.js']),
 'test_live.py':('Test','Verify chat behavior with a disposable local server and synthetic messages.',
 'The test imports NovaChat’s actual event formatter. A temporary socket stands in for the model so no personal state or conversation is required.',
 [('Import','spec=importlib'),('Serve','async with serve('),('Freeze',"await a('freeze')"),('Deliver','await send(receipt)'),('Switch',"await send(dict(type='session_switched'")],['signals.js','controls.js',EVENTS]),
 'README.md':('Reference','Find the launch, usage and verification instructions.',
 'Use this to distinguish offline examples from a connection to the active chat. The working guide is always available if Atlas is offline.',
 [('Explore','## Start exploring'),('Rebuild','## Rebuild')],[])
}
def attach(here):
    def key_for(name):
        if name.startswith('workspace/'):return name
        return W if name=='Observatory.cmd' else ROOT+name
    folder=ROOT.rstrip('/')
    files={folder:['Observatory interface, local build and verification.','Folder',None,[],[]]}
    meta={folder:{'type':'Folder'}}
    snapshots={}
    for name,(kind,simple,why,anchors,refs) in PARTS.items():
        key=key_for(name)
        path=here/name
        if key==W and not path.is_file():path=here.parents[2]/name
        text=path.read_text(encoding='utf8')
        lines=text.splitlines()
        steps=[]
        for label,match in anchors:
            start=lines.index('def attach(here):') if name=='catalogue.py' and label!='Describe' else 0
            found=next((i for i,line in enumerate(lines[start:],start+1) if match in line),None)
            if not found:raise ValueError((name,match))
            steps.append([label,lines[found-1].strip()[:120],found])
        files[key]=[simple,kind,None,[],[]]
        meta[key]=dict(type=kind,roleObs=why,route=steps,lines=len(lines),
                       refs=[[key_for(other),0,'Related component'] for other in refs])
        snapshots[key]={'raw':base64.b64encode(gzip.compress(text.encode(),mtime=0)).decode(),'obs':True}
    return [json.dumps(v,ensure_ascii=False,separators=(',',':')).replace('</','<\\/') for v in (files,meta,snapshots)]
