# Last updated: 2026-12-28 20:34:22
# @nova: Build and validate the documentation-only Nova migration inventory without importing Nova.
from pathlib import Path
import argparse, ast, csv, hashlib, io, json, os, re, sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p/'nova_start.py').is_file() and (p/'nova_body/nova_paths.py').is_file())
CODE = ['nova','nova_computer','nova_config','nova_cortex','nova_forge','nova_imagination','nova_lancedb','nova_logs','nova_memory','nova_play','nova_runtime','nova_senses','nova_voice','nova_witness','tests']
EXT = {'.py','.cmd','.bat','.ps1','.sh','.js','.cjs','.css','.html','.md','.txt','.json','.jsonl','.toml','.yaml','.yml','.spec','.jinja'}
SKIP = {'__pycache__','.venv','venv','node_modules','.git','Temp','temp','logs','dist','build','models','cache','recordings','screenshots','state','voices','reports','assets'}
PRIVATE = re.compile(r'(secret|credential|password|token|\.env)',re.I)
SPLIT = {
 'nova_cortex': {'audit_protocol':'checking/audit_protocol','context_budget':'context/budget','discourse':'thinking/discourse','drives':'thinking/drives','executive':'thinking/wake_cycle','integrity':'checking/integrity','loadout':'thinking/specialist_picker','nova_status':'runtime/status','principals':'thinking/principals','request_contract':'context/request_contract','task_workspace':'thinking/task_staging','tasking':'thinking/task_board','tunables':'settings/tunables','verification':'checking/verification','witness':'checking/witness','workspace_context':'context/grounding'},
 'nova_voice': {'nova':'thinking/reply_loop','provider_diagnostics':'runtime/model/provider_diagnostics','tool_result':'acting/tool_results','tool_router':'acting/tool_router'},
 'nova_runtime': {'conversation_context':'context/messages','koels_equip':'runtime/model/specialist_loader','llama_control':'runtime/model/model_server','model_client':'runtime/model/model_calls','model_guard':'runtime/model/model_guard','transcript_store':'runtime/conversation_store'},
 'nova_lancedb': {'hippocampus':'memory/memory_store','indexer':'memory/memory_indexer','embedder':'memory/embedder','backfill':'memory/memory_backfill'},
 'nova_logs': {'logger':'runtime/logbook/log_writer','retention':'runtime/logbook/log_retention'},
 'nova_play': {'curio':'creating/curio'},
}
PACKAGES = {'nova_computer':'acting/computer','nova_config':'settings/config','nova_forge':'creating/forge','nova_imagination':'creating/imagination','nova_runtime':'runtime','nova_senses':'senses','nova_logs':'runtime/logbook','nova_witness':'checking/evaluation'}
TOOLS = {'nova_chat':'faces/nova_chat','voice_gateway':'faces/voice_gateway','nova_console':'faces/nova_console','nova_collaboration':'faces/nova_collaboration','nova_sync':'upkeep/nova_sync','nova_updater':'upkeep/nova_updater','architecture_map':'maps/architecture_map'}
TOOL_FILES = {'audit_queue.py':'upkeep/code_health/audit_queue.py','audit_scripts.py':'upkeep/code_health/audit_scripts.py','restructure.py':'upkeep/code_health/restructure.py','janitor.py':'upkeep/janitor.py','build_manifest.py':'maps/build_manifest.py','calls.py':'maps/calls.py','calls_order.py':'maps/calls_order.py','NovaLauncher.py':'launch/NovaLauncher.py'}

def normalized(raw):
    return re.sub(rb'(?m)^(?:[ \t]*# Last updated:.*|_Last updated:.*_|<!-- Last updated:.*-->)[ \t]*\r?\n',b'',raw).replace(b'\r\n',b'\n')

def proposed_mapping(rel):
    p=Path(rel); parts=p.parts
    if parts[0]=='nova_body':
        pkg=parts[1] if len(parts)>2 else ''
        sub='/'.join(parts[2:])
        stage='S1a' if pkg in ('nova_cortex','nova_voice','nova_lancedb','nova_witness') else 'S1b'
        if pkg=='tests' or not pkg: return rel,'retain', 'S0', 'Bootstrap/tests remain; update consumers only in separately approved migration.'
        if p.suffix not in {'.py','.cmd','.sh'}: return rel,'retain-review','S0b','Resource/document/generated output: preserve; inventory companion assets before moving its consumer.'
        if pkg=='nova_witness' and p.suffix=='.cmd': return 'general_tools/launch/witness/'+p.name,'proposed-move','S2','Model support scripts are external launch tools, not evaluation code.'
        if sub=='__init__.py' and pkg in ('nova_cortex','nova_voice','nova_lancedb','nova_memory','nova_play'):
            return rel,'compatibility-review','S1a' if pkg!='nova_memory' and pkg!='nova_play' else 'S1b','Split/public facade: preserve exports and identity; do not merge initializers or delete before compatibility spike.'
        if len(parts)==3 and p.stem in SPLIT.get(pkg,{}): target=SPLIT[pkg][p.stem]+p.suffix
        elif pkg=='nova_memory': target='memory/'+sub
        elif pkg in PACKAGES: target=PACKAGES[pkg]+'/'+sub
        else: return rel,'retain-review','S0b','No reviewed destination; hold before migration.'
        note='Preserve module behavior; rewrite imports/path assumptions with compatibility and relocation gates.'
        if pkg=='nova_witness': note='BLOCKED until relative cases/dev/controls/holdout/images resources are resolved; retain-review companions do not move with this code.'
        if pkg=='nova_computer': note+=' Verify guest provisioning transfer and guest-side paths; credential/state files stay in place.'
        return 'nova_body/nova/'+target,'proposed-move',stage,note
    if parts[0]=='general_tools':
        if len(parts)==2:
            if p.name in TOOL_FILES: return 'general_tools/'+TOOL_FILES[p.name],'proposed-move','S2','Update launch/import consumers and packaging together.'
            return rel,'retain-review','S0b','Cloud transport/NCL dispatcher: retain until dependency ownership is decided; do not infer unused.'
        pkg=parts[1]
        if pkg in TOOLS:
            if p.suffix in {'.json','.jsonl','.yaml','.yml'}: return rel,'retain-review','S0b','Potential config/state/fixture: classify contents and consumer path before deciding move; not read by inventory.'
            return 'general_tools/'+TOOLS[pkg]+'/'+'/'.join(parts[2:]),'proposed-move','S2','Keep subtree relation; update root-depth, launch, packaging, sync and environment dependencies.'
    return rel,'retain','S0','Root launcher/config remains; update references in the corresponding approved slice.'


def mapping(rel):
    if rel.startswith('nova_body/nova/'):
        return rel, 'canonical', 'S1', 'Canonical body implementation; edit this path.'
    if rel.startswith(('general_tools/faces/', 'general_tools/upkeep/', 'general_tools/maps/', 'general_tools/launch/')):
        return rel, 'canonical', 'S2', 'Canonical external implementation or companion resource; inspect ownership before editing data.'
    target,action,stage,reason=proposed_mapping(rel)
    old=ROOT/rel;new=ROOT/target
    if action=='proposed-move' and old.name=='__init__.py' and new.parent.is_dir() and not new.exists() and 'Legacy package' in old.read_text(encoding='utf-8-sig'):
        return str(Path(target).parent).replace('\\','/'),'compatibility',stage,'Legacy package facade forwards to a canonical namespace package directory.'
    if action=='proposed-move' and new.is_file():
        raw=old.read_bytes()
        text=raw.decode('utf-8-sig',errors='replace')
        if 'Compatibility entry' in text or 'Compatibility launcher' in text or 'Legacy compatibility' in text or 'Legacy package' in text or 'import facade.' in text:
            return target,'compatibility',stage,'Compatibility entry retained; implementation lives at the target. Do not fork its behavior.'
        if raw==new.read_bytes():
            return target,'compatibility-mirror',stage,'Byte-identical compatibility payload. Edit canonical source and refresh this mirror until old-path retirement is verified.'
    return target,action,stage,reason

def paths():
    out=[]
    for base in [ROOT/'nova_body'/x for x in CODE]+[ROOT/'general_tools']:
        if not base.exists(): continue
        for folder,dirs,files in os.walk(base):
            dirs[:]=sorted(x for x in dirs if x not in SKIP and not Path(folder,x).is_symlink())
            for f in sorted(files):
                p=Path(folder,f)
                if (PRIVATE.search(f) and p.suffix not in {'.py','.cmd','.sh','.ps1'}) or p.is_symlink(): continue
                if p.suffix.lower() in EXT or f in ('pre-commit','pre-push','golden-layout-LICENSE'): out.append(p)
    out += [p for p in ROOT.iterdir() if p.is_file() and (p.suffix in {'.py','.cmd'} or p.name in ('.gitignore','.aignore'))]
    out.append(ROOT/'nova_body/nova_paths.py')
    return sorted(set(out), key=lambda p:p.relative_to(ROOT).as_posix())

def build():
    rows=[]; deps=[]; parse_errors=[]
    scanned=paths()
    reference_names=sorted({p.name for p in scanned if p.name not in {'__init__.py','__main__.py','README.md','calls.md','requirements.txt'}},key=lambda name: (-len(name),name))
    references=re.compile(r'(?<![\w.])(?:'+ '|'.join(re.escape(n) for n in reference_names)+r')(?![\w.])')
    for p in scanned:
        rel=p.relative_to(ROOT).as_posix()
        if p.name in ('migration_manifest.tsv','migration_dependencies.tsv','MIGRATION_MANIFEST.md'): continue
        target,action,stage,reason=mapping(rel)
        content_safe=p.suffix not in {'.json','.jsonl','.yaml','.yml'}
        raw=p.read_bytes() if content_safe else b''
        text=raw.decode('utf-8-sig',errors='replace')
        digest=hashlib.sha256(normalized(raw)).hexdigest() if content_safe else 'metadata-only'
        purpose=''; purpose_line=''
        for n,line in enumerate(text.splitlines()[:50],1):
            if '@nova:' in line:
                purpose=line.split('@nova:',1)[1].replace('-->','').strip(); purpose_line=str(n); break
        if not purpose: purpose='Purpose review required; see source and Orient navigation.' if content_safe else 'Structured resource; contents intentionally not read.'
        local_imports=[]
        if p.suffix=='.py':
            try:
                tree=ast.parse(text)
                for node in ast.walk(tree):
                    if isinstance(node,ast.Import): names=[x.name for x in node.names]
                    elif isinstance(node,ast.ImportFrom): names=['.'*node.level+(node.module or '')]
                    else: continue
                    for name in names:
                        if name.startswith(('.', 'nova','general_tools','cloud_call','injector','architecture_map','voice_gateway')):
                            local_imports.append(name); deps.append([rel,str(node.lineno),'import',name,stage])
            except SyntaxError as e: parse_errors.append(rel+':'+str(e.lineno))
        if content_safe:
            patterns={'depth':'parents[','parent.parent':'parent.parent','source-anchor':'__file__','guest-provisioning':'provision','search-path':'sys.path','dynamic-import':'import_module','dynamic-load':'spec_from_file_location','body-root':'NOVA_BODY','workspace-root':'NOVA_WORKSPACE','environment':'.venv','legacy-root':'general_tools','body-path':'nova_body','created-path':'Nova_Created','state-path':'Tasking','provider-cache':'prompt_cache','serialization':'pickle'}
            for n,line in enumerate(text.splitlines(),1):
                for kind,needle in patterns.items():
                    if needle in line: deps.append([rel,str(n),kind,needle,stage])
                for name in sorted(set(references.findall(line))):
                    deps.append([rel,str(n),'file-reference',name,stage])
        kind='code' if p.suffix in {'.py','.js','.cjs'} else 'launcher' if p.suffix in {'.cmd','.bat','.ps1','.sh'} else 'resource-or-doc'
        rows.append([rel,target,action,stage,kind,'body' if rel.startswith('nova_body/') else 'external-tools' if rel.startswith('general_tools/') else 'workspace',purpose,purpose_line,digest,';'.join(sorted(set(local_imports))),reason])
    return rows,deps,parse_errors

def tsv(purpose,header,rows):
    buf=io.StringIO(newline=''); buf.write('# @nova: '+purpose+'\n')
    w=csv.writer(buf,delimiter='\t',lineterminator='\n'); w.writerow(header); w.writerows(rows); return buf.getvalue()

def outputs():
    rows,deps,errors=build()
    targets={}; failures=[]
    for row in rows:
        if row[2]=='proposed-move':
            if row[1].casefold() in targets: failures.append('Target collision: '+row[1])
            targets[row[1].casefold()]=row[0]
            if (ROOT/row[1]).exists(): failures.append('Destination already exists: '+row[1])
    failures += ['Python parse failure: '+e for e in errors]
    files={'migration_manifest.tsv':tsv('Current canonical paths, retained compatibility entries and remaining proposed moves; never an execution plan.', ['source','proposed_path','disposition','stage','kind','owner','purpose','purpose_line','normalized_sha256','local_imports','migration_note'], rows),
           'migration_dependencies.tsv':tsv('Static import and path-coupling candidates with source line numbers; inspect when retiring compatibility.', ['source','line','kind','evidence_token','stage'], deps)}
    return files,failures,{'files':len(rows),'proposed_moves':sum(r[2]=='proposed-move' for r in rows),'coupling_candidates':len(deps),'parse_errors':errors}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Check or refresh migration documentation; never move source files or import Nova.')
    parser.add_argument('--workspace',type=Path,default=ROOT)
    parser.add_argument('--write',action='store_true',help='Atomically refresh the two fixed Orient TSV outputs. Default is read-only checking.')
    args=parser.parse_args(); ROOT=args.workspace.resolve(); out=ROOT/'Orient'
    if not (ROOT/'nova_body/nova_paths.py').is_file() or not out.is_dir(): parser.error('Expected Nova workspace with Orient and nova_body/nova_paths.py')
    files,failures,stats=outputs()
    if not failures:
        for name,data in files.items():
            destination=out/name
            if args.write:
                temporary=destination.with_name(destination.name+'.tmp')
                temporary.write_text(data,encoding='utf-8',newline=''); os.replace(temporary,destination)
            elif not destination.exists() or destination.read_text(encoding='utf-8')!=data:
                failures.append('Stale or missing: Orient/'+name)
    print(json.dumps({'mode':'write' if args.write else 'check','stats':stats,'failures':failures},indent=2))
    sys.exit(bool(failures))
