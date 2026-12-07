"""Evidence-linked research distillation, not neural model training. Standard library only."""
from pathlib import Path
import argparse, collections, csv, hashlib, json, re, zipfile

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
VERSION = '1.1.0'
NAME_EQUIVALENCES = {'德绍包豪斯校舍':'德绍校舍'} # Explicit adapter reviewed for this dataset; not fuzzy matching.

def same_entity(name, entity):
    alternatives = {entity['label'], *re.split('[;；]', entity.get('aliases',''))}
    return name in alternatives or NAME_EQUIVALENCES.get(name) == entity['label']

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def split_ids(value):
    return sorted(set(x.strip() for x in value.split(';') if x.strip()))

def normalized(value):
    return re.sub(r'[\W_]+', '', value.casefold())

def index_unique(rows, label):
    result = {r['id']: r for r in rows}
    if len(result) != len(rows):
        raise ValueError(f'{label}: duplicate id')
    return result

def validate_evidence_review(reviews, units):
    """Prevent an audit for old statements, missing claims, or invented human signoff."""
    ri = {r['knowledge_id']:r for r in reviews}
    if len(ri) != len(reviews) or set(ri) != set(units):
        raise ValueError('evidence review coverage mismatch')
    for uid,u in units.items():
        r=ri[uid]
        if r['statement_sha256'] != hashlib.sha256(u['statement'].encode('utf-8')).hexdigest():
            raise ValueError('stale evidence review '+uid)
        if split_ids(r['source_ids']) != split_ids(u['source_ids']):
            raise ValueError('evidence review source mismatch '+uid)
        if r.get('human_review_added') is not False or r.get('human_reviewer') or r.get('human_review_date'):
            raise ValueError('evidence review cannot create human signoff '+uid)
        if not all(r.get(k) for k in ('reviewed_locator','support_basis','decision','limitation','review_type','review_date')):
            raise ValueError('incomplete evidence review '+uid)
    return ri

def build(root=ROOT):
    sources = read(root/'atlas/sources.json')
    units = read(root/'atlas/knowledge_units.json')
    relations = read(root/'atlas/relations.json')
    entities = read(root/'atlas/entities.json')
    si = index_unique(sources, 'sources')
    ui = index_unique(units, 'units')
    ei = index_unique(entities, 'entities')
    index_unique(relations, 'relations')
    reviews = validate_evidence_review(read(root/'atlas/evidence_review.json'),ui)
    by_unit = collections.defaultdict(list)
    for rel in relations:
        if rel['knowledge_id'] not in ui or rel['subject_id'] not in ei or rel['object_id'] not in ei:
            raise ValueError(f'broken relation {rel["id"]}')
        u = ui[rel['knowledge_id']]
        if not (same_entity(u['subject'],ei[rel['subject_id']]) and rel['predicate']==u['predicate'] and same_entity(u['object'],ei[rel['object_id']])):
            raise ValueError(f'relation/claim mismatch {rel["id"]}')
        if split_ids(rel['source_ids']) != split_ids(u['source_ids']) or rel['epistemic_status'] != u['epistemic_status']:
            raise ValueError(f'relation/evidence mismatch {rel["id"]}')
        by_unit[u['id']].append(rel['id'])
    cards = []
    for u in units:
        refs = split_ids(u['source_ids'])
        if not refs or any(s not in si for s in refs) or not u['locator'].strip():
            raise ValueError(f'missing source or locator {u["id"]}')
        if u['epistemic_status'] not in ('来源明示', '本文分析'):
            raise ValueError(f'unknown epistemic status {u["id"]}')
        if len(by_unit[u['id']]) != 1:
            raise ValueError(f'expected one existing relation {u["id"]}')
        # Public anonymous status is retained; private human-review data is never read.
        cards.append({k:u[k] for k in ('id','subject','predicate','object','statement','locator','epistemic_status','review_status','theme','period')})
        cards[-1].update(source_ids=refs, relation_ids=by_unit[u['id']],
            evidence_kind='已登记释义及定位；未在本系统重新抓取原文',
            source_independence='尚需按作品及引证链判断；数量不等于独立证据',
            inference_boundary='来源明示不等于一手事实或已验证成效' if u['epistemic_status']=='来源明示' else '研究解释，不自动升级为历史事实')
        cards[-1]['source_review'] = reviews[u['id']]
    duplicates, possible_conflicts = [], []
    texts=collections.defaultdict(list); pairs=collections.defaultdict(list)
    for u in units:
        texts[normalized(u['statement'])].append(u['id'])
        pairs[(u['subject'],u['predicate'])].append(u)
    duplicates=[ids for ids in texts.values() if len(ids)>1]
    for (subject,predicate), rows in pairs.items():
        if len(set(u['object'] for u in rows))>1:
            possible_conflicts.append({'subject':subject,'predicate':predicate,'ids':[u['id'] for u in rows],
                'status':'同主谓多宾语，可能正常并列；仅提示人工辨析，不判为真实冲突'})
    with (root/'data/case_comparisons.csv').open(encoding='utf-8-sig',newline='') as f:
        cases=list(csv.DictReader(f))
    for c in cases:
        for field in ('evidence_ids','interpretation_ids'):
            c[field]=split_ids(c[field])
            if any(i not in ui for i in c[field]):raise ValueError('broken case')
        if any(ui[i]['epistemic_status']!='来源明示' for i in c['evidence_ids']):raise ValueError('case evidence type')
        if any(ui[i]['epistemic_status']!='本文分析' for i in c['interpretation_ids']):raise ValueError('case analysis type')
    files=['atlas/sources.json','atlas/knowledge_units.json','atlas/relations.json','atlas/entities.json','data/case_comparisons.csv','atlas/evidence_review.json']
    payload={'version':VERSION,'generated_on':'2026-12-07','sources':sources,'cards':cards,'relations':relations,'entities':entities,'cases':cases,
        'duplicate_groups':duplicates,'possible_conflicts':possible_conflicts,
        'statistics':{'sources':len(sources),'cards':len(cards),'relations':len(relations),'nodes':len(entities),
          'explicit':sum(c['epistemic_status']=='来源明示' for c in cards),'interpretive':sum(c['epistemic_status']=='本文分析' for c in cards),
          'core':sum(c['id'].startswith('K') for c in cards),'extension':sum(c['id'].startswith('A') for c in cards),
          'duplicate_groups':len(duplicates),'possible_conflicts':len(possible_conflicts),'new_historical_units':0},
        'inputs':{p:fingerprint(root/p) for p in files},'name_equivalences':NAME_EQUIVALENCES,
        'scope':'对已有知识表进行证据关联与研究综合；未训练模型，未自动读取全文，未自动核实史实，未改变人工核验状态。'}
    return payload

def check_candidate(candidate, payload):
    """Mechanical gates only. A structurally valid candidate remains semantically unreviewed."""
    errors=[]
    for k in ('id','subject','predicate','object','statement','locator','evidence_excerpt'):
        if not isinstance(candidate.get(k),str) or not candidate[k].strip():errors.append('缺少字段 '+k)
    refs=candidate.get('source_ids')
    ids={s['id'] for s in payload['sources']}
    if not isinstance(refs,list) or not refs or any(not isinstance(s,str) or s not in ids for s in refs):errors.append('来源必须引用已登记来源')
    if candidate.get('epistemic_status') not in ('来源明示','本文分析'):errors.append('证据身份不合法')
    if candidate.get('status')!='needs_semantic_review':errors.append('候选不得自称已审核或已入库')
    if candidate.get('human_reviewer') or candidate.get('human_review_date'):errors.append('公开候选不得附私人署名记录')
    if candidate.get('id') in {c['id'] for c in payload['cards']}:errors.append('候选ID与正式命题重名')
    exact=[c['id'] for c in payload['cards'] if normalized(c['statement'])==normalized(candidate.get('statement',''))]
    possible=[c['id'] for c in payload['cards'] if c['subject']==candidate.get('subject') and c['predicate']==candidate.get('predicate') and c['object']!=candidate.get('object')]
    return {'candidate_id':candidate.get('id'),'structural_errors':errors,'exact_duplicates':exact,'possible_conflicts':possible,
        'release_status':'blocked' if errors or exact else 'needs_semantic_review',
        'meaning':'结构通过不等于语义核验；可能冲突不等于已证实矛盾；本命令不写回正式库。'}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check',action='store_true',help='Compare checked-in derived products with current inputs')
    ap.add_argument('--candidate',type=Path,help='Check exported browser candidates without writing back to knowledge tables')
    ap.add_argument('--package',type=Path,help='Export derived evidence package as a ZIP')
    args=ap.parse_args();p=build()
    js='window.DISTILLATION_DATA='+json.dumps(p,ensure_ascii=False,sort_keys=True).replace('</','<\\/')+';\n'
    ledger=''.join(json.dumps(c,ensure_ascii=False,sort_keys=True)+'\n' for c in p['cards'])
    products={'data.json':json.dumps(p,ensure_ascii=False,indent=2)+'\n','data.js':js,'evidence_ledger.jsonl':ledger}
    if args.candidate:
        pack=read(args.candidate)
        if pack.get('input_hashes')!=p['inputs']:raise SystemExit('候选依赖的知识库版本已变化；请重新比对，不允许旧包直接入库。')
        rows=pack.get('candidates')
        if not isinstance(rows,list):raise SystemExit('缺少候选列表')
        if len({c.get('id') for c in rows})!=len(rows):raise SystemExit('重复候选ID')
        results=[check_candidate(c,p) for c in rows]
        print(json.dumps(results,ensure_ascii=False,indent=2))
        if any(r['release_status']=='blocked' for r in results):raise SystemExit(1)
        return
    for name,value in products.items():
        if args.check:
            if not (HERE/name).exists() or (HERE/name).read_text(encoding='utf-8')!=value:raise SystemExit('派生文件不同步: '+name)
        else:(HERE/name).write_text(value,encoding='utf-8')
    if args.package:
        with zipfile.ZipFile(args.package,'w',zipfile.ZIP_DEFLATED) as z:
            for name,value in products.items():z.writestr(name,value)
            z.writestr('README.txt',p['scope']+'\n输入哈希见data.json；不包含私人署名表。')
    print(json.dumps(p['statistics'],ensure_ascii=False,indent=2))

if __name__=='__main__':main()
