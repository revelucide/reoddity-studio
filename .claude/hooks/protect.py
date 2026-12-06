#!/usr/bin/env python3
"""PreToolUse guard: blocks any write, edit, move or delete that touches a protected path.
Protected = approved/frozen assets. Changing one requires a new version and the owner's approval, never an in-place edit."""
import sys, json, re, os
PROTECTED = re.compile(r'(^|/)(frozen|MC01_v3|stage1_approved|ub/pkg|s2|s3|s3b|s4|s41|s5|v3|pkg_v3|out3|releases)(/|$)|(^|/)assets\.lock\.json$|(^|/)s6/engine/stage6_environment_registry\.json$'
                       r'|(^|/)(fp_lib|ik_lock|loco|loco_checks|loco_export|ik|ik_checks|anim|checks|corr|thigh|transfer2|hem_candidate|rsetup_loco)\.py$')
d = json.load(sys.stdin); tool = d.get('tool_name', ''); inp = d.get('tool_input', {})
def block(why):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
          "permissionDecisionReason": f"Protected asset: {why}. Approved assets are immutable; propose a new version for owner approval instead."}})); sys.exit(0)
if tool in ('Write', 'Edit', 'MultiEdit', 'NotebookEdit'):
    p = os.path.normpath(inp.get('file_path') or inp.get('notebook_path') or '').replace('/home/claude/work/', '')
    if PROTECTED.search(p): block(p)
elif tool == 'Bash':
    c = inp.get('command', '')
    if re.search(r'\b(rm|mv|cp|truncate|shred|sed\s+-i|chmod|ln|tee|dd|rsync|tar\s+-?x|unzip)\b|>', c):
        for tok in re.split(r'[\s;&|<>()"\']+', c):
            t = os.path.normpath(tok.replace('/home/claude/work/', '')) if tok else ''
            if t and not t.startswith('-') and PROTECTED.search(t) and not re.search(r'\b(sha256sum|cat|ls|head|python3 -I)\b.*' + re.escape(tok) + r'\s*$', c):
                if re.search(r'(>|\b(rm|mv|truncate|shred|sed\s+-i|chmod|tee|dd)\b)[^;&|]*' + re.escape(tok), c): block(tok)
sys.exit(0)
