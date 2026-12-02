from pathlib import Path
import json,csv,re,collections
R=Path(__file__).resolve().parents[1];A=R/'atlas'
def read(n):return json.loads((A/f'{n}.json').read_text(encoding='utf-8'))
names=['sources','entities','knowledge_units','relations','graphs','statistics'];D={n:read(n) for n in names}
for name in names[:4]:
 rows=D[name];assert len({r['id'] for r in rows})==len(rows),name+' duplicate IDs'
 with (A/f'{name}.csv').open(encoding='utf-8-sig',newline='') as f:c=list(csv.DictReader(f))
 assert len(c)==len(rows),name+' CSV count'
 for x,y in zip(rows,c):
  for k,v in x.items():assert y[k]==(json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else str(v)),(name,k)
es={e['id']:e for e in D['entities']};ss={s['id']:s for s in D['sources']};ks={k['id']:k for k in D['knowledge_units']}
assert len({e['label'] for e in es.values()})==len(es)
canon=lambda v:{'汉内斯迈耶':'汉斯·梅耶','德绍包豪斯校舍':'德绍校舍'}.get(v,v)
assert len(D['relations'])==len(ks)==len({r['knowledge_id'] for r in D['relations']})
for r in D['relations']:
 k=ks[r['knowledge_id']]
 assert es[r['subject_id']]['label']==canon(k['subject']) and es[r['object_id']]['label']==canon(k['object'])
 for field in ['predicate','source_ids','epistemic_status','theme','period']:assert r[field]==k[field]
for k in ks.values():
 assert k['locator'] and k['statement'] and all(s in ss for s in k['source_ids'].split(';'))
 if k['id'].startswith('A'):assert k['human_reviewer']==k['human_review_date']=='' and k['epistemic_status']=='来源明示'
for s in ss.values():assert s['url'].startswith('https://') and s['access_scope']
original=json.loads((R/'data/knowledge_units.json').read_text(encoding='utf-8'))
for k in original:
 for field,v in k.items():assert ks[k['id']][field]==v,(k['id'],field,'original changed')
assert len(original)==52 and len([k for k in ks if k.startswith('K')])==52
for g in D['graphs']:
 expected={canon(k[f]) for k in ks.values() if k['theme']==g['title'] for f in ['subject','object']}
 assert set(g['nodes'])==expected
s=D['statistics'];assert s['entities']==len(es) and s['sources']==len(ss) and s['relations']==len(ks)==s['knowledge_units'] and s['new_units']==101 and s['topic_units']==52
assert s['per_theme']==dict(collections.Counter(k['theme'] for k in ks.values()))
assert s['source_languages']==dict(collections.Counter(x.get('language','中文') for x in ss.values()))
page=(R/'atlas.html').read_text(encoding='utf-8');embedded=json.loads(re.search(r'<script id="payload" type="application/json">(.*?)</script>',page,re.S).group(1))
assert D==embedded,'viewer data mismatch'
assert len(re.findall(r'<script\b',page))==2 and not re.search(r'<script[^>]+src=',page),'unexpected external script'

# Auxiliary standards are projections of existing records, not new historical claims.
taxonomy=read('taxonomy');categories=read('entity_categories');dictionary=read('relation_dictionary')
assert len(taxonomy)==6 and len({x['type'] for x in taxonomy})==6
counts=dict(collections.Counter(e['type'] for e in es.values()))
assert counts==s['entity_types']=={x['type']:x['count'] for x in taxonomy}
assert len(categories)==len(es)==len({x['entity_id'] for x in categories})
for c in categories:
 assert c['label']==es[c['entity_id']]['label'] and c['type']==es[c['entity_id']]['type'] and c['subtype']
assert len(dictionary)==len({x['predicate'] for x in dictionary})==len({r['predicate'] for r in D['relations']})==119
assert {x['predicate'] for x in dictionary}=={r['predicate'] for r in D['relations']}
for x in dictionary:
 links=[r for r in D['relations'] if r['predicate']==x['predicate']]
 assert x['actual_count']==len(links) and set(x['knowledge_ids'].split(';'))=={r['knowledge_id'] for r in links}
 assert x['actual_subject_types']==';'.join(sorted({es[r['subject_id']]['type'] for r in links}))
 assert x['actual_object_types']==';'.join(sorted({es[r['object_id']]['type'] for r in links}))
 assert x['epistemic_status']==';'.join(sorted({r['epistemic_status'] for r in links}))
 assert set(x['source_ids'].split(';'))=={sid for r in links for sid in r['source_ids'].split(';')}
 assert all(x[f] for f in ['definition','subject_role','object_role','restriction','example','group'])
assert sum(x['actual_count'] for x in dictionary)==len(D['relations'])
for name in ['taxonomy','entity_categories','relation_dictionary']:
 with (A/f'{name}.csv').open(encoding='utf-8-sig',newline='') as f:csvrows=list(csv.DictReader(f))
 jsonrows=read(name);assert len(csvrows)==len(jsonrows)
 for x,y in zip(jsonrows,csvrows):
  for k,v in x.items():assert y[k]==str(v),(name,k)
print(json.dumps(dict(status="pass",entities=len(es),knowledge_units=len(ks),sources=len(ss),original_units_unchanged=52,new_units=101,types=6,defined_predicates=119),ensure_ascii=False))
