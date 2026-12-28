# Last updated: 2026-12-29 05:36:46
# @nova: Attach explanations, relationships and verified line anchors for Observatory's own files.
import base64,gzip,json
ROOT='workspace/general_tools/faces/observatory/'
W='workspace/Observatory.cmd'
EVENTS='workspace/general_tools/faces/nova_chat/response_events.py'
# Each step must still resolve to a line in the shipping file.
PARTS={
 'test_atlas.py':('Test','Verify the map, source versions and removal of private paths.',
 'A temporary Git index simulates newly added, modified and untracked files. The worker is replaced with synthetic data.',
 [('Resolve','def test_imports'),('Revoke','def test_topology'),('Compare','def test_drop')],['atlas_graph.py','test_live_files.py']),
 'test_atlas_browser.py':('Test','Exercise Atlas in a disposable desktop and narrow browser window.',
 'The fixture follows a call into source, checks the return link and proves the reader can pause, reconnect and stop when hidden.',
 [('Prepare','def verify_atlas('),('Serve','with LocalDesk('),('Read','.atTarget[data-n'),('Resize','page.set_viewport_size')],['atlas-live.js','test_atlas.py']),
 'atlas-live.js':('Code','Watch real calls and explore current Python connections.',
 'Stars group tracked modules by responsibility. Arrows come from current code. Only recorded entries and successful local actions make them light up. Open the caller or the function in Files.',
 [('Open','function makeAtlas('),('Map','function draw('),('Observe','async function tick('),('Pulse','function light('),('Read source','function source(')],['atlas_graph.py','atlas-live.css','source-panel.js']),
 'atlas-live.css':('Style','Keep the sky and activity readable in wide and narrow windows.',
 'Two panes stack when docked. Reduced motion retains the observed state without the travelling light.',
 [('Structure','.atBody{'),('Stars','.atStar{'),('Stack','@container'),('Motion','prefers-reduced-motion')],['atlas-live.js']),
 'atlas_graph.py':('Code','Connect the live Files index to the NovaChat call feed.',
 'Parses tracked Python without running it. Separates imports, selected HTTP requests and a known file loader. Filters both ends of an observed call against that same source index.',
 [('Parse','def parse_module('),('Connect','def connections('),('Refresh','def topology('),('Relay','def events(')],['desktop.py','live_files.py','atlas-live.js']),
 'Observatory.cmd':('Launch','Open Observatory without starting the model.',
 'The launcher changes into the application folder, builds a local page and opens it only on success. Its output is ignored by Git and Drive.',
 [('Choose folder','pushd '),('Build','python -B'),('Open','python -B desktop.py')],['build.py','desktop.py']),
 'build.py':('Code','Create a single HTML file from the guide, Atlas and the source inventory.',
 'The builder accepts known guide hashes and reads a fixed list of historical Git blobs. It writes the finished page through a temporary file so an interrupted build leaves the previous version usable.',
 [('Check inputs','def build('),('Verify','if sha(src)'),('Attach sources','if \',blobs3='),('Publish locally','os.replace(')],['catalogue.py','observatory.css','sky.js','signals.js','observatory.js','controls.js']),
 'catalogue.py':('Code','Connect this app to its own file explorer.',
 'Each description has a set of source anchors. A missing anchor fails the build so a code change cannot silently leave the diagram pointing at the wrong statement.',
 [('Describe','PARTS={'),('Resolve','def attach('),('Check','if not found:'),('Package','snapshots[key]')],['build.py']),
 'observatory.js':('Code','Arrange the home screen, fixed Atlas nodes and selected steps.',
 'The map uses a stable position for each component. Receipt order is drawn separately from the permanent connections. The inspector opens reviewed source anchors and related tests.',
 [('Map','const obsNodes='),('Example','function sampleObs('),('Locate','function contextObs('),('Draw','function mapObs('),('Inspect','function inspectorObs(')],['signals.js','sky.js','controls.js']),
 'controls.js':('Code','Handle Atlas playback and navigation in the local and offline guides.',
 'The desktop sends live events to the embedded guide. The file opened offline uses saved examples. A frozen view holds a copy of the current sequence.',
 [('Display','function paintObs('),('Playback','function playObs('),('Freeze','function freezeObs('),('Actions','function obsAction(')],['signals.js','observatory.js']),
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
 [('Import','spec=importlib'),('Serve','async with serve('),('Freeze',"await a('freeze')"),('Deliver','await send(receipt)'),('Switch',"await send(dict(type='session_switched'")],['signals.js','panels.js',EVENTS]),
 'test_desk.py':('Test','Move and restore panels and read a changing test document.',
 'A temporary folder and mock controller check the launch button, route guards and workspace without running Nova.',
 [('Create','with LocalDesk('),('Move',"drag('.grip'"),('Watch',"get_by_role('heading',name='Updated guide')"),('Start',"click('[data-chat=start]')")],['desktop.py','desk.js','panels.js']),
 'desk.html':('Resource','Define the desktop, tool dock and movable surface.',
 'The outer document owns the workspace. The separate guide instances keep their positions when a tool is hidden.',
 [('Home','id="welcome"'),('Launchers','id="launchers"'),('Tools','id="quick"')],['desk.js','desk.css']),
 'desk.js':('Code','Open, move, resize, minimize and arrange tools on a single desktop.',
 'The desk remembers sidebar settings and layouts in this browser. Clicking a visible tool in the dock minimizes its window. Restoring it reuses the same frame. Dragging to an edge snaps the window.',
 [('Start','function startDesk'),('Sidebar','function initSidebar'),('Toggle','function toggleDockTool'),('Open','function openPanel'),('Move','function moving'),('Save','function storePanel')],['inside-desk.js','panels.js']),
 'desk.css':('Resource','Size the dock, panels, grip targets and responsive controls.',
 'On smaller displays the front window fills the work area. The dock still reaches every open tool.',
 [('Dock','#dock{'),('Panels','.window{'),('Small screens','@media(max-width:699px)')],['desk.html']),
 'inside-desk.js':('Code','Open related guide entries in their own panels.',
 'A guide can ask its parent to open a particular route. Incoming messages are accepted only from the owning desk.',
 [('Select route','function deskTarget'),('Open','function deskRoute'),('Receive',"addEventListener('message'")],['desk.js']),
 'panels.js':('Code','Coordinate NovaChat, Atlas receipts and current Orient guides.',
 'Only the outer chat panel sends requests. Atlas receives status and receipts without the message bodies. Documentation refresh is read-only.',
 [('Chat','function makeChat'),('Receive','ws.onmessage'),('Route','signalDesk();renderDeskChat()'),('Docs','async function updateDocs')],['signals.js','desktop.py']),
 'live_files.py':('Code','List eligible source from Git and read the selected file as it changes.',
 'The desktop rechecks the Git index on each request, excludes private or linked files, and compares a content revision. No edits are accepted through this interface.',
 [('Index','def _tracked('),('Filter','def _eligible('),('Inspect','def _regular('),('List','def listing('),('Read','def read(')],['desktop.py','source-panel.js','test_live_files.py']),
 'test_source_panel.py':('Test','Check the live Files panel with disposable browser and source data.',
 'An invented Git checkout verifies live edits, source removal, the guided map, mobile navigation and the offline archive without opening any personal file.',
 [('Fixture','def verify_reader('),('Open','with LocalDesk('),('Edit','write(GATEWAY, content.replace'),('Revoke','git("rm"'),('Offline','offline=True')],['test_live_files.py','source-panel.js']),
 'test_live_files.py':('Test','Check source listing, privacy rules and file updates in a disposable Git repository.',
 'The tests create invented fixtures and temporary links, then verify that only tracked UTF-8 source reaches the page.',
 [('Set up','def setUp('),('Approve','def test_only_tracked'),('Refresh','def test_an_edit'),('Block','def test_links'),('Serve','def test_desk_routes')],['live_files.py','desktop.py']),
 'source-panel.js':('Code','Follow current source and switch between the reader and the guided map.',
 'The panel searches paths and purpose lines, reads the selected file while open and keeps the scroll position when the code changes. The guide has its own dated source list.',
 [('Open','function makeSourcePanel('),('Choose','function choose('),('Read','function readSource('),('Display','function paintSource('),('Navigate','function routeFile(')],['desk.js','desktop.py','source-panel.css','inside-desk.js']),
 'source-panel.css':('Resource','Size the live file browser and make changed lines easy to find.',
 'A wide window shows the list beside the code. A docked or narrow window switches between its list and its reader.',
 [('Frame','.sourcePanel{'),('Browse','.sourceShelf{'),('Code','.sourceCode{'),('Edit','.changedLine'),('Narrow','@container(max-width:740px)')],['source-panel.js']),
 'desktop.py':('Code','Serve the local desk, live files and Orient guides, and relay controller actions.',
 'The loopback service checks the page key before serving tracked source or selected documentation. Start NovaChat opens the controller if its port is free. A separate Start Nova click asks that controller to start the model and services.',
 [('Check','def controller'),('Launch','def launch_chat'),('Power','def power_on'),('Read','def do_GET'),('Request','def do_POST')],['desk.html','panels.js']),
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
