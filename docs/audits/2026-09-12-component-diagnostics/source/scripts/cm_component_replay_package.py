"""Build deterministic local replay archives from reviewed, hash-bound files."""
import hashlib
import json
from pathlib import Path
import zipfile

from scripts.cm_component_diagnostics_study import ROOT,AUDIT,read,validate
from scripts.cm_historical_replay_check import check


def pack(name,root,paths):
    paths=sorted(set(paths));output=AUDIT/(name+'.zip');entries=[]
    with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_STORED) as archive:
        for relative in paths:
            path=(root/relative).resolve()
            if not path.is_relative_to(root.resolve()):raise ValueError('archive path escapes root')
            data=path.read_bytes();info=zipfile.ZipInfo(relative,(2026,9,12,0,0,0));info.external_attr=0o100644<<16
            archive.writestr(info,data);entries.append(dict(path=relative,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
    with zipfile.ZipFile(output) as archive:
        assert len(archive.namelist())==len(entries)
        assert all(hashlib.sha256(archive.read(r['path'])).hexdigest()==r['sha256'] for r in entries)
    return dict(path=output.name,bytes=output.stat().st_size,sha256=hashlib.sha256(output.read_bytes()).hexdigest(),files=entries)


def main():
    protocol=read(AUDIT/'PAIRED-PROTOCOL.json');validate(protocol);rows=[]
    files=[row['path'] for row in protocol['files']]
    files.append('docs/audits/2026-09-12-component-diagnostics/PAIRED-PROTOCOL.json')
    rows.append(pack('component-paired-replay',ROOT,files))
    for name,directory in [('windows-replay','historical-windows'),('h6-replay','historical-h6-v2'),
                           ('linux-drift-replay','historical-linux'),('corpus-drift-replay','historical-corpus-v2'),
                           ('native-v6-drift-replay','historical-native-v6-v2')]:
        root=ROOT/'build'/directory;check(root);plan=read(root/'REPLAY-PLAN.json')
        rows.append(pack(name,root,[r['path'] for r in plan['files']]+['REPLAY-PLAN.json']))
    root=AUDIT/'decisionmaking-partition-v2'
    rows.append(pack('decisionmaking-partition-replay',root,[p.name for p in root.iterdir() if p.is_file()]))
    record=dict(schema='cm-component-historical-local-packages/v1',status='prepared_verified_not_uploaded',
                archives=rows,paid_execution_authorized=False)
    with (AUDIT/'PACKAGES.json').open('x',encoding='utf-8') as stream:json.dump(record,stream,indent=2)
    print(json.dumps([dict(path=r['path'],bytes=r['bytes'],files=len(r['files'])) for r in rows],indent=2))


if __name__=='__main__':main()
