import os, html
OUT = '/home/claude/out'
P = 'archive/mfg-chemical/restorable/main/default'
F = 'foundation/main/default'
def esc(s): return html.escape(str(s), quote=False)
def write(rel, text):
    p = os.path.join(OUT, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', newline='\n').write(text)
HDR = '<?xml version="1.0" encoding="UTF-8"?>\n'
NS = 'xmlns="http://soap.sforce.com/2006/04/metadata"'
def el(tag, val): return f'<{tag}>{esc(val)}</{tag}>'
def wrap(root, body): return f'{HDR}<{root} {NS}>\n{body}\n</{root}>\n'

MANIFEST = {}
def add(mtype, member): MANIFEST.setdefault(mtype, set()).add(member)

FIELDS = []   # (object, apiName, editable) for permission set
def field(obj, api, label, ftype, base=P, perm=True, editable=True, **kw):
    b = [el('fullName', api), el('label', label)]
    d = kw.get('desc')
    if d: b.append(el('description', d))
    if kw.get('help'): b.append(el('inlineHelpText', kw['help']))
    if ftype == 'Text':
        b += [el('length', kw.get('length', 255)), el('required', 'false'), el('type', 'Text')]
        if kw.get('external'): b += [el('externalId', 'true'), el('unique', 'true'), el('caseSensitive', 'false')]
        else: b += [el('externalId', 'false'), el('unique', 'false')]
    elif ftype == 'LongTextArea':
        b += [el('length', 32768), el('type', 'LongTextArea'), el('visibleLines', kw.get('lines', 5))]
    elif ftype in ('Number', 'Currency', 'Percent'):
        b += [el('precision', kw.get('precision', 18)), el('scale', kw.get('scale', 0 if ftype == 'Number' else 2)),
              el('required', 'false'), el('type', ftype)]
        if ftype == 'Number': b += [el('externalId', 'false'), el('unique', 'false')]
    elif ftype == 'Date':
        b += [el('required', 'false'), el('type', 'Date')]
    elif ftype == 'Checkbox':
        b += [el('defaultValue', 'false'), el('type', 'Checkbox')]
    elif ftype == 'Picklist':
        b += [el('required', 'false'), el('type', 'Picklist')]
        if kw.get('global'):
            b.append(f'<valueSet><restricted>true</restricted><valueSetName>{kw["global"]}</valueSetName></valueSet>')
        else:
            vals = ''.join(f'<value><fullName>{esc(v)}</fullName><default>{"true" if v == kw.get("default") else "false"}</default><label>{esc(v)}</label></value>' for v in kw['values'])
            b.append(f'<valueSet><restricted>true</restricted><valueSetDefinition><sorted>false</sorted>{vals}</valueSetDefinition></valueSet>')
    elif ftype == 'Lookup':
        b += [el('deleteConstraint', 'SetNull'), el('referenceTo', kw['to']), el('relationshipLabel', kw['rlabel']),
              el('relationshipName', kw['rname']), el('required', 'false'), el('type', 'Lookup')]
    elif ftype == 'MasterDetail':
        b += [el('referenceTo', kw['to']), el('relationshipLabel', kw['rlabel']), el('relationshipName', kw['rname']),
              el('relationshipOrder', 0), el('reparentableMasterDetail', 'false'), el('type', 'MasterDetail'),
              el('writeRequiresMasterRead', 'false')]
        perm = False
    elif ftype == 'Formula':
        rt = kw['returns']
        b += [el('formula', kw['formula']), el('formulaTreatBlanksAs', kw.get('blanks', 'BlankAsZero'))]
        if rt in ('Number', 'Currency', 'Percent'):
            b += [el('precision', 18), el('scale', kw.get('scale', 0 if rt == 'Number' else 2))]
        b.append(el('type', rt))
        editable = False
    elif ftype == 'Summary':
        b += [el('summarizedField', kw['summarized']) if kw.get('summarized') else '', el('summaryForeignKey', kw['fk'])]
        for fl in kw.get('filters', []):
            b.append(f'<summaryFilterItems><field>{fl[0]}</field><operation>{fl[1]}</operation><value>{esc(fl[2])}</value></summaryFilterItems>')
        b += [el('summaryOperation', kw['op']), el('type', 'Summary')]
        b = [x for x in b if x]
        editable = False
    import re as _re
    b = [x for x in b if x]
    b = [b[0]] + sorted(b[1:], key=lambda x: _re.match(r'<(\w+)', x).group(1))
    body = '\n    '.join(b)
    write(f'{base}/objects/{obj}/fields/{api}.field-meta.xml', f'{HDR}<CustomField {NS}>\n    {body}\n</CustomField>\n')
    add('CustomField', f'{obj}.{api}')
    if perm: FIELDS.append((obj, api, editable))
