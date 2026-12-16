#!/usr/bin/env python3
"""The Stage 6 scene-plan schema accepts approved library expression ids (and still rejects unknown ones). usage: python3 tests/stage6_library/test_schema_library_expr.py"""
import os, sys, copy, jsonschema
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); sys.path.insert(0, os.path.join(R, 's6', 'engine'))
import stage6_scene_assembler as SA, stage6_directed as D
fails = 0
def check(name, ok, info=''):
    global fails; fails += not ok; print(('PASS' if ok else 'FAIL'), name, info)
S = SA.schema6(); node = S['properties']['face']['properties']['segments']['items']['properties']['expr']
V = lambda x: jsonschema.Draft202012Validator(node).is_valid(x) if hasattr(jsonschema, 'Draft202012Validator') else jsonschema.Draft7Validator(node).is_valid(x)
lib = sorted(D.library_expressions())
check('library ids present', set(lib) >= {'LIB_DELIGHTED', 'LIB_CONTENT_SMILE', 'LIB_DREAD'}, str(lib))
for e in ('EXP_02_DEADPAN', 'RELIEF', *lib): check(f'accepts {e}', V(e))
for e in ('LIB_UNKNOWN', 'exp_02_deadpan', 'VISEME_AA'): check(f'rejects {e}', not V(e))
print('ALL PASS' if not fails else f'{fails} FAILED'); sys.exit(1 if fails else 0)
