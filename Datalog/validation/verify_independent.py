"""Independent offline verification, not a replacement for notebook/clingo/Morph-KGC.
Supports only the simple rule and YARRRML fragment used in this solution.
Run from project root: python validation/verify_independent.py
"""
import csv, json, re, operator
from collections import defaultdict, Counter
from pathlib import Path
import pandas as pd
import yaml
import rdflib as rdf
from rdflib.namespace import RDF, RDFS, OWL, XSD
ROOT=Path(__file__).resolve().parents[1]
import os
os.chdir(ROOT)
OUT=Path('results');OUT.mkdir(exist_ok=True)
# Expand actual mapping YAML; no hand-written substitute graph.
config=yaml.safe_load(Path('part2_rdf/cms_mappings.yaml').read_text())
prefix=config['prefixes']; assert 'on' in prefix

def iri(s):
    k,v=s.split(':',1);return rdf.URIRef(prefix[k]+v)
def subst(s,row):return re.sub(r'\$\(([^)]+)\)',lambda m: row[m[1]],s)
graph=rdf.Graph(); used={}
for k,m in config['mappings'].items():
    filename=m['sources'][0][0].split('~')[0]
    with open(Path('data')/filename,encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f); cols=set(reader.fieldnames); mapped=set(re.findall(r'\$\(([^)]+)\)',str(m)))
        assert cols==mapped,(k,cols,mapped)
        used[k]=0
        for row in reader:
            used[k]+=1;s=iri(subst(m['s'],row))
            for po in m['po']:
                o=po['o'];v=subst(o['value'],row)
                obj=iri(v) if o.get('type')=='iri' else rdf.Literal(v,datatype=iri(o['datatype']))
                graph.add((s,iri(po['p']),obj))
onto=rdf.Graph().parse('part2_rdf/cms_ontology.owl',format='xml')
for p in set(graph.predicates())-{RDF.type}:
    assert (p,RDF.type,OWL.ObjectProperty) in onto or (p,RDF.type,OWL.DatatypeProperty) in onto
    d=onto.value(p,RDFS.domain);r=onto.value(p,RDFS.range);assert d and r
    for s,o in graph.subject_objects(p):
        assert any(t==d or (t,RDFS.subClassOf,d) in onto for t in graph.objects(s,RDF.type)),(s,p,d)
        if isinstance(o,rdf.URIRef):assert (o,RDF.type,r) in graph,(s,p,o,r)
        else:assert o.datatype==r,(s,p,o,r)
for c in graph.objects(None,RDF.type):assert (c,RDF.type,OWL.Class) in onto
kg=graph+onto
sparql={}
for i in range(1,8):
    print("Running SPARQL",i,flush=True)
    q=kg.query(Path(f'part2_rdf/sparql/query{i}.sparql').read_text());rows={tuple(x.toPython() for x in row) for row in q};sparql[i]=rows
    pd.DataFrame(sorted(rows,key=str),columns=list(map(str,q.vars))).to_csv(OUT/f'sparql_query{i}.csv',index=False)
# Execute the unchanged notebook's exact RDF-to-Datalog export code.
nb=json.loads(Path('A3_notebook.ipynb').read_text()); env={'re':re,'rdflib':rdf,'RDF':RDF,'Counter':Counter,'mapped_data':graph,'TRIPLES_FILE':OUT/'kg_triples.lp'}
exec(''.join(nb['cells'][21]['source']),env)
graph.serialize(OUT/'cms_graph.ttl',format='turtle')
# Minimal bottom-up evaluator of the actual .lp rules: predicate groups are in
# dependency order; recursion within a group repeats to fixed point. Comparisons
# and negative literals require already-bound variables. No aggregates or ASP.
def split(s):
    parts=[];start=0;depth=0;quote=False;escape=False
    for i,ch in enumerate(s):
        if quote:
            if escape:escape=False
            elif ch=='\\':escape=True
            elif ch=='"':quote=False
        elif ch=='"':quote=True
        elif ch=='(':depth+=1
        elif ch==')':depth-=1
        elif ch==',' and depth==0:parts.append(s[start:i].strip());start=i+1
    return parts+[s[start:].strip()]
def atom(s):
    m=re.fullmatch(r'(\w+)\((.*)\)',s.strip());assert m,s
    return m[1],split(m[2])
def var(t):return t[0].isupper() or t=='_'
def const(t):return json.loads(t) if t.startswith('"') else int(t) if re.fullmatch(r'-?\d+',t) else t
def value(t,e):return e[t] if var(t) else const(t)
def match(args,row,e):
    e=e.copy()
    for t,x in zip(args,row):
        if t=='_':continue
        if var(t):
            if t in e and e[t]!=x:return None
            e[t]=x
        elif const(t)!=x:return None
    return e
def solve(files):
    facts=defaultdict(set); groups={}; constraints=[]
    for file in files:
        for line in Path(file).read_text().splitlines():
            line=line.split('%',1)[0].strip()
            if not line:continue
            assert line.endswith('.'),line
            line=line[:-1]
            if ':-' not in line:
                pred,args=atom(line);facts[pred].add(tuple(map(const,args)));continue
            head,body=map(str.strip,line.split(':-',1))
            if not head:constraints.append(split(body));continue
            pred,args=atom(head);groups.setdefault(pred,[]).append((args,split(body)))
    ops={'!=':operator.ne,'>=':operator.ge,'<=':operator.le,'>':operator.gt,'<':operator.lt,'=':operator.eq}
    def evaluate(body):
        bindings=[{}]
        for term in body:
            negative=term.startswith('not ');s=term[4:] if negative else term
            if '(' in s:
                p,a=atom(s);rows=facts[p];new=[]
                # build an index on bound argument positions for this step
                if not bindings:return []
                positions=[i for i,t in enumerate(a) if t!='_' and (not var(t) or t in bindings[0])]
                index=defaultdict(list)
                for row in rows:index[tuple(row[i] for i in positions)].append(row)
                for e in bindings:
                    candidates=index.get(tuple(value(a[i],e) for i in positions),[])
                    matches=[m for row in candidates if (m:=match(a,row,e)) is not None]
                    if negative:
                        if not matches:new.append(e)
                    else:new.extend(matches)
                bindings=new
            else:
                m=re.fullmatch(r'(.+?)\s*(>=|<=|!=|>|<|=)\s*(.+)',s);assert m,s
                a,o,b=m.groups();bindings=[e for e in bindings if ops[o](value(a.strip(),e),value(b.strip(),e))]
        return bindings
    for pred,rules in groups.items():
        while True:
            n=len(facts[pred]); derived=set()
            for args,body in rules:
                for e in evaluate(body):derived.add(tuple(value(t,e) for t in args))
            facts[pred].update(derived)
            if len(facts[pred])==n:break
    for c in constraints:assert not evaluate(c),('integrity violation',c)
    return facts
p1=solve(['part1_datalog/kb_facts.lp','part1_datalog/kb_rules.lp','part1_datalog/queries.lp'])
p2=solve([OUT/'kg_triples.lp','part2_rdf/datalog/queries.lp'])
for name,results,indices in [('part1_query',p1,range(1,6)),('datalog_query',p2,[1,3,4,5,6,7])]:
    for i in indices:
        rows=results[f'query{i}']; assert rows or (name=='datalog_query' and i==6)
        pd.DataFrame(sorted(rows,key=str),columns=[f'arg{k}' for k in range(1,(len(next(iter(rows))) if rows else 2)+1)]).to_csv(OUT/f'{name}{i}.csv',index=False)
for i in [1,3,4,5,6,7]:assert sparql[i]==p2[f'query{i}'],(i,sparql[i]^p2[f'query{i}'])
# Cross-check against direct relational joins independent of RDF and rules.
t={p.stem:pd.read_csv(p) for p in Path('data').glob('*.csv')};c=t['courses'].drop_duplicates();o=t['offerings'];pr=t['professors'];s=t['students'];tr=t['transcript'];u=t['universities']
a=o.merge(c,on=['courseId','universityId'],validate='many_to_one').merge(pr,left_on='professorId',right_on='profId',suffixes=('','_prof'),validate='many_to_one');b=tr.merge(a,on='offeringId',validate='many_to_one')
assert sparql[1]=={(int(b[(b.courseId=='mie444')&(b.universityId==u.loc[u.universityName=='University of Toronto','universityId'].iloc[0])].grade.max()),)}
assert sparql[2]==set((x,) for x in c.loc[c.courseId.str.fullmatch('[A-Za-z]{3}2[0-9]{2}'),'courseName'])
def names(ids):return set(map(tuple,s.loc[s.studentId.isin(ids),['firstName','lastName']].values))
prof_counts=a.drop_duplicates(['profId','courseId','universityId']).groupby('profId').size();assert sparql[3]==set(map(tuple,pr.loc[pr.profId.isin(prof_counts[prof_counts>=2].index),['firstName','lastName']].values))
assert sparql[4]==names(b.loc[(b.firstName=='Patrick')&(b.lastName=='Flores'),'studentId'])
assert sparql[5]==names(set(s.studentId)-set(b.loc[(b.firstName=='Kelsey')&(b.lastName=='Lewis'),'studentId']))
ctrl=b[b.courseName=='Control Systems I']; fail=b[b.grade<=49];pair=ctrl.merge(fail,on='studentId',suffixes=('_ctrl','_fail'));assert sparql[6]==names(pair.loc[(pair.courseId_ctrl!=pair.courseId_fail)|(pair.universityId_ctrl!=pair.universityId_fail),'studentId'])
assert sparql[7]==set(map(tuple,pd.concat([s,pr])[['firstName','lastName','email']].values))
# Q1c counterfactual: adding a passing completion for a previously eligible student.
assert ('Sofia','Rossi') in p1['query2'];tmp=OUT/'counterfactual.lp';tmp.write_text('completed(s05, mie368, 50).\n');changed=solve(['part1_datalog/kb_facts.lp',tmp,'part1_datalog/kb_rules.lp','part1_datalog/queries.lp']);assert ('Sofia','Rossi') not in changed['query2'];tmp.unlink()
summary={'source_rows':used,'ontology_triples':len(onto),'mapped_triples':len(graph),'class_counts':dict(Counter(str(x).split('#')[-1] for x in graph.objects(None,RDF.type))), 'part1_counts':{i:len(p1[f'query{i}']) for i in range(1,6)},'sparql_counts':{i:len(sparql[i]) for i in range(1,8)},'datalog_counts':{i:len(p2[f'query{i}']) for i in [1,3,4,5,6,7]},'rule_counts':{k:len(p1[k]) for k in ['passed','failed','requires','missingPrereq','canTake']},'native_engines':'Not run: clingo, Morph-KGC and owlrl unavailable; package installation blocked.'}
(OUT/'validation_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2));print('All independent checks passed.')
