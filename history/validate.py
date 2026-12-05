from pathlib import Path
import base64,gzip,json,re,hashlib,csv
R=Path(__file__).resolve().parent
def load():
 s=(R/'data.js').read_text(encoding='utf-8');m=re.search(r'const PACKED_HISTORY="([A-Za-z0-9+/=]+)";',s);assert m
 return json.loads(gzip.decompress(base64.b64decode(m[1])))
def validate(d):
 cs=d['chapters'];es=d['entities'];us=d['knowledge_units'];rs=d['relations'];ss=d['sources'];st=d['statistics']
 assert {c['number'] for c in cs}==set(range(1,38))
 assert len(ss)==2 and len({s['id'] for s in ss})==2
 assert len({e['id'] for e in es})==len(es)
 assert len({u['id'] for u in us})==len(us)
 assert len({r['id'] for r in rs})==len(rs)
 assert len(us)==len(rs)==st['index_relations'] and len(es)==st['index_nodes']
 em={e['id']:e for e in es};um={u['id']:u for u in us};cm={c['id']:c for c in cs};sources={s['id'] for s in ss}
 for u in us:
  assert u['epistemic_status']=='文本索引' and u['source_ids'] in sources
  assert u['chapter_id'] in cm
  c=cm[u['chapter_id']];assert u['source_ids']==c['source_id']
  pg=int(re.search(r'PDF第(\d+)页',u['locator'])[1]);assert 1<=pg<=c['pdf_pages']
  assert u['object'] in u['context_preview'] or u['object'] in {'工艺美术运动','科学管理','批量生产','霍恩住宅','居住空间','家具与室内','材料与工艺','生产组织','设计教育','制度与政策','贸易与殖民','传播与印刷','展览与博物馆','交通与基础设施','消费与市场','劳动与社会','儿童空间','织物'}
 for r in rs:
  assert r['subject_id'] in em and r['object_id'] in em and r['knowledge_id'] in um
  u=um[r['knowledge_id']];assert em[r['subject_id']]['label']==u['subject'] and em[r['object_id']]['label']==u['object']
  assert r['predicate']==u['predicate'] and r['source_ids']==u['source_ids']
 for g in d['graphs']:assert set(g['nodes'])<=set(em)
 manifest=json.loads((R/'manifest.json').read_text(encoding='utf-8'))
 assert len(manifest)==406 and sum(x['kind']=='.pdf' for x in manifest)==46
 assert sum(x['pages'] or 0 for x in manifest if x['kind']=='.pdf' and not x['duplicate_of'])==1612
 assert len([x for x in manifest if x['duplicate_of'] and x['kind']=='.pdf'])==1
 # Core research claims retain their original scale, and are not mixed with text indexes.
 core=json.loads((R.parent/'atlas/knowledge_units.json').read_text(encoding='utf-8'));assert len(core)==153
 assert not ({u['id'] for u in core}&set(um))
 return {'chapters':len(cs),'book_volumes':len(ss),'index_nodes':len(es),'index_relations':len(rs),'original_bauhaus_units':len(core),'auto_approved_history_claims':0}
if __name__=='__main__':print(json.dumps(validate(load()),ensure_ascii=False,indent=2))
