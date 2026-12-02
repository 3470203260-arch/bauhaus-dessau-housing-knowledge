"""Reproduce scale, retrieval results and figure provenance without network access."""
from pathlib import Path
from collections import Counter
import json, sqlite3, hashlib, struct

R=Path(__file__).resolve().parent.parent
def read(path):return json.loads((R/path).read_text(encoding='utf-8'))
def evaluate():
 u=read('atlas/knowledge_units.json');e=read('atlas/entities.json');s=read('atlas/sources.json');r=read('atlas/relations.json');stats=read('atlas/statistics.json')
 core=read('data/knowledge_units.json');ce=read('data/entities.json');cs=read('data/sources.json');cr=read('data/relations.json')
 con=sqlite3.connect(f'file:{(R/"knowledge.sqlite").as_posix()}?mode=ro',uri=True)
 specs=[
 ('Q1','三类住宅基础记述',"SELECT id,subject,predicate,object FROM knowledge_units WHERE subject IN ('大师住宅','托尔滕排屋','外廊住宅') AND epistemic_status='来源明示' ORDER BY id;",['K035','K036','K037','K038','K039','K040','K042','K043','K044']),
 ('Q2','方法与项目责任并置',"SELECT id,subject,predicate,object FROM knowledge_units WHERE subject='梅耶设计方法' OR predicate IN ('设计实施','设计领导') ORDER BY id;",['K007','K008','K009','K010','K011','K012','K042','K043']),
 ('Q3','分析身份单列',"SELECT id,subject,predicate,object FROM knowledge_units WHERE epistemic_status='本文分析' ORDER BY id;",['K045','K046','K047','K048','K049','K050','K051','K052'])]
 cases=[]
 for qid,title,sql,expected in specs:
  actual=[x[0] for x in con.execute(sql)];assert actual==expected,(qid,actual)
  cases.append(dict(id=qid,title=title,engine='原专题SQLite',query=sql,count=len(actual),knowledge_ids=actual))
 con.close()
 more=[('Q4','基础训练与正式建筑系的区别',{'A020','A021','A024','A025','A026'}),('Q5','学缘、课程与传统的并置',set(f'A{i:03}' for i in range(87,95))),('Q6','织物的结构、材料与空间功能',set(f'A{i:03}' for i in range(68,74)))]
 for qid,title,selected in more:
  rows=sorted([x for x in u if x['id'] in selected],key=lambda x:x['id']);actual=[x['id'] for x in rows];assert set(actual)==selected
  cases.append(dict(id=qid,title=title,engine='综合层JSON，按公开编号集合筛选',query='id in '+', '.join(sorted(selected)),count=len(rows),knowledge_ids=actual,source_ids=sorted({sid for x in rows for sid in x['source_ids'].split(';')})))
 figures=[]
 provenance=read('docs/screenshot_provenance.json')
 for f in provenance['captures']:
  raw=(R/f['file']).read_bytes();width,height=struct.unpack('>II',raw[16:24]);sha=hashlib.sha256(raw).hexdigest()
  assert [width,height]==f['dimensions'] and sha==f['sha256']
  figures.append(dict(file=f['file'],width=width,height=height,sha256=sha))
 assert len(figures)==3
 assert len(core)==len(cr)==52 and len(u)==len(r)==153 and len(ce)==69 and len(e)==207 and len(cs)==9 and len(s)==19
 assert Counter(x['epistemic_status'] for x in core)=={'来源明示':44,'本文分析':8}
 assert Counter(x['epistemic_status'] for x in u)=={'来源明示':145,'本文分析':8}
 assert sum(stats['per_theme'].values())==len(u)
 public_signed=sum(bool(x.get('human_reviewer') and x.get('human_review_date')) for x in u)
 assert public_signed==0
 return dict(evaluated_on='2026-12-02',scope='结构、查询与截图一致性；不认证历史真伪或代替人工审辨',
  topic=dict(sources=len(cs),nodes=len(ce),knowledge_units=len(core),relations=len(cr),source_explicit=44,analysis=8),
  comprehensive=dict(sources=len(s),nodes=len(e),knowledge_units=len(u),relations=len(r),source_explicit=145,analysis=8,new_units=101),
  per_theme=stats['per_theme'],public_signed_records=public_signed,new_units_pending_personal_review=101,cases=cases,figures=figures)

if __name__=='__main__':
 result=evaluate()
 if '--write' in __import__('sys').argv:(R/'atlas/evaluation_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 else:
  saved=read('atlas/evaluation_results.json');assert saved==result,'Saved evaluation results are stale'
 print(json.dumps(dict(status='pass',queries={x['id']:x['count'] for x in result['cases']},figures=len(result['figures']),topic_units=result['topic']['knowledge_units'],comprehensive_units=result['comprehensive']['knowledge_units']),ensure_ascii=False))
