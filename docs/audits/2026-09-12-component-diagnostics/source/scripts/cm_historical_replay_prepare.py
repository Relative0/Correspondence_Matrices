"""Recover only hash-exact historical inputs without executing or altering them.

Local preparation accepts recorded files and their exact newline encodings. Each
accepted encoding must match an existing independent size and SHA-256 binding.
The previously exhausted missing-backend search is explicitly excluded.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import struct

ROOT=Path(__file__).resolve().parents[1]
AUDIT=ROOT/'docs/audits/2026-09-12-component-diagnostics'
OLD='docs/audits/2026-08-25-cm-deep-performance/remaining-work/maximal-safe-20260827-192909/continuation-20260829-125214/'
MISSING='4b80a27fa4de67bf35fb13d76ea9d6cd679bfb6dafc8b554741f4987c49bcbdc'
MANIFESTS={
    'c38':'docs/recognition/c38_linux_confirmation/c38_linux_upload_manifest.json',
    'architecture':'docs/recognition/architecture_comparison_freeze_20260903/FREEZE.json',
    'ladder_package':'docs/recognition/architecture_query_ladder_followup_execution_20260903/UPLOAD_MANIFEST.json',
    'h6':'docs/research/verification/cm-h6-fresh-process-memory-freeze-2026-09-08/FREEZE.json',
    'portfolio':'docs/recognition/runs/native-portfolio-development-20260903-001/manifest.json',
    'reassessment':'docs/recognition/runs/neural-native-portfolio-reassessment-development-20260903-001/manifest.json',
    'prior_reassessment':'docs/recognition/runs/neural-architecture-reassessment-development-20260902-001/manifest.json',
    'native_v6':OLD+'RUNPOD-NATIVE-SCOUT-UPLOAD-MANIFEST-V6-20260829.json',
    'corpus':OLD+'RUNPOD-CORPUS-UPLOAD-MANIFEST-V2.json',
    'linux':'docs/recognition/linux_confirmation/linux_one_pass_upload_manifest.json',
    'native_development':'docs/recognition/runs/native-fused-slot-development-20260902-002/manifest.json',
}


def digest(data):return hashlib.sha256(data).hexdigest()


def safe_path(root,relative):
    path=PurePosixPath(relative.replace('\\','/'))
    if path.is_absolute() or '..' in path.parts or ':' in str(path):raise ValueError('unsafe replay path')
    if any(p.startswith('.env') or p in ('.git','.ssh') or p.endswith(('.pem','.key','.db','.sqlite'))
           or 'credential' in p.lower() or 'token_cache' in p.lower() for p in path.parts):
        raise ValueError('excluded sensitive path')
    result=(root/str(path)).resolve()
    if not result.is_relative_to(root.resolve()):raise ValueError('replay path escapes root')
    return result


def variants(data,path):
    yield 'retained_bytes',data
    if Path(path).suffix.lower() in ('.py','.json','.md','.txt','.csv','.jsonl'):
        lf=data.replace(b'\r\n',b'\n')
        if lf!=data:yield 'LF_exact_hash_recovery',lf
        crlf=lf.replace(b'\n',b'\r\n')
        if crlf!=data:yield 'CRLF_exact_hash_recovery',crlf


def write_new(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        if path.read_bytes()!=data:raise ValueError('refusing to replace replay evidence')
        return
    with path.open('xb') as stream:stream.write(data)


def json_new(path,value):
    write_new(path,(json.dumps(value,indent=2,sort_keys=True)+'\n').encode())


def find_exact(row,roots):
    if row['sha256']==MISSING:return None,'prior_bounded_search_exhausted_not_repeated'
    for root in roots:
        path=safe_path(root,row['path'])
        if not path.is_file():continue
        for mode,data in variants(path.read_bytes(),row['path']):
            if ('bytes' not in row or len(data)==row['bytes']) and digest(data)==row['sha256']:
                return data,dict(root=str(root),path=row['path'],encoding=mode)
    return None,'not_present_in_targeted_local_sources'


def bindings(document,manifest):
    rows=[]
    for row in document.get('files',[]):
        rows.append(dict(path=row['source'],bytes=row['bytes'],sha256=row['sha256'],role='source'))
    for row in document.get('source_closure',[]):rows.append(dict(row,role='source'))
    for path,row in document.get('sources',{}).items():
        rows.append(dict({'sha256':row} if isinstance(row,str) else row,path=path,role='source'))
    for path,row in document.get('artifacts',{}).items():
        rows.append(dict({'sha256':row} if isinstance(row,str) else row,
                         path=(PurePosixPath(manifest).parent/path).as_posix(),role='artifact'))
    for row in document.get('inputs',{}).values():rows.append(dict(row,role='input'))
    native=document.get('native_library')
    if native:rows.append(dict(path=native['path'],bytes=native['bytes'],sha256=native['sha256'],role='native'))
    unique={}
    for row in rows:unique[(row['path'],row['sha256'])]=row
    return list(unique.values())


def pe_identity(data):
    if data[:2]!=b'MZ':raise ValueError('not a PE binary')
    offset=struct.unpack_from('<I',data,0x3c)[0]
    if data[offset:offset+4]!=b'PE\0\0':raise ValueError('invalid PE signature')
    return dict(machine=hex(struct.unpack_from('<H',data,offset+4)[0]),
                optional_header_magic=hex(struct.unpack_from('<H',data,offset+24)[0]),
                bytes=len(data),sha256=digest(data))


def prepare(output,roots):
    output.mkdir(parents=True,exist_ok=True)
    if (output/'PREPARATION.json').exists():raise FileExistsError('completed preparation exists')
    groups={}
    for name,relative in MANIFESTS.items():
        source=next((safe_path(root,relative) for root in roots if safe_path(root,relative).is_file()),None)
        if source is None:
            groups[name]=dict(status='missing_manifest',path=relative);continue
        payload=source.read_bytes();document=json.loads(payload);rows=[]
        write_new(output/'manifests'/f'{name}.json',payload)
        for binding in bindings(document,relative):
            data,origin=find_exact(binding,roots)
            row=dict(binding,status='recovered' if data is not None else 'missing',origin=origin)
            if data is not None:
                row['observed_bytes']=len(data)
                write_new(output/'blobs'/binding['sha256'],data)
                if binding['path'].endswith('.dll'):row['pe']=pe_identity(data)
            rows.append(row)
        group=dict(path=relative,manifest_sha256=digest(payload),rows=rows,
                   counts=dict(Counter(row['status'] for row in rows)),
                   status='inputs_recovered' if all(r['status']=='recovered' for r in rows) else 'incomplete')
        for key in ('runtime','source_checkpoint','interpreter'):
            if key in document:group[key]=document[key]
        interpreter=document.get('interpreter')
        if interpreter:
            # Only the explicitly recorded interpreter is inspected; no credential stores.
            path=Path(interpreter['path'])
            match=path.is_file() and path.stat().st_size==interpreter['bytes'] and digest(path.read_bytes())==interpreter['sha256']
            group['interpreter_available_at_recorded_path']=match
            group['remote_interpreter_note']='Exact path and executable identity are required by the unchanged verifier.'
        groups[name]=group
    triage_path=ROOT/'docs/audits/2026-09-12-cm-count-closures/REGRESSION-TRIAGE.json'
    triage=json.loads(triage_path.read_bytes())
    json_new(output/'PREPARATION.json',dict(schema='cm-historical-replay-preparation/v1',
        status='preparation_only_no_historical_tests_executed',groups=groups,
        historical_test_ids=triage['rows'],triage_sha256=digest(triage_path.read_bytes()),
        paid_execution_authorized=False,published_evidence_changed=False,
        missing_backend_search_repeated=False))
    return groups


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--retained-root',type=Path,required=True);args=parser.parse_args()
    groups=prepare(args.output,[ROOT,args.retained_root.resolve()])
    print(json.dumps({name:group.get('counts',group['status']) for name,group in groups.items()},indent=2))
