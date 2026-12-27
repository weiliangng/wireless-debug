"""Run pinned production parser definitions without importing dashboard GUI dependencies.

The source snapshots are tracked verbatim with SHA256 provenance. This loads
only explicitly named definitions from their syntax trees. GUI behavior is not
tested by this module. No parser or field list is reimplemented here.
"""
import ast
from dataclasses import dataclass
import math
from pathlib import Path

_root=Path(__file__).resolve().parents[2]/'vendor'/'scv2-dashboard-contract'

def _load(path,names):
    tree=ast.parse(path.read_text(encoding='utf-8'))
    nodes=[]
    for node in tree.body:
        declared={getattr(node,'name',None)}
        if isinstance(node,ast.Assign):
            declared.update(t.id for t in node.targets if isinstance(t,ast.Name))
        if declared & set(names): nodes.append(node)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),globals())

_load(_root/'telemetry_schema.py',{'T2_EXTENSION_FIELDS'})
_load(_root/'scv2_dashboard.py',{'Field','FIELDS','T2_FIELDS','REMOVED_REFEREE_FIELDS','T4_FIELDS','parse_t1','demo_sample'})
_load(_root/'wireless.py',{'WirelessRecord'})
