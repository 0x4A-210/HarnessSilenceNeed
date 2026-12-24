"""Train on the 48 local C/C++ cases; deliberately does not run identification."""
import csv, hashlib, importlib.util, json, os, re, subprocess, sys
from pathlib import Path
from openai import OpenAI
import tiktoken

root=Path(__file__).resolve().parent
workspace=root.parent
sys.path.insert(0,str(root/'harness-evaluation'))
import preprocess_cases
up=root/'REACCEPT-upstream/identification'
spec=importlib.util.spec_from_file_location('extract_author',up/'extract_raw_experiences.py')
author=importlib.util.module_from_spec(spec); spec.loader.exec_module(author)
out=root/'c48-deepseek-training'
out.mkdir(exist_ok=True)
model='deepseek/deepseek-v4.1-flash'
env=os.environ.copy()
env['OPENAI_API_KEY']=env['SMARTBRAIN_API_KEY']
env['OPENAI_API_BASE']='https://api.360.cn/v1'
env['HF_HUB_OFFLINE']='1'; env['TRANSFORMERS_OFFLINE']='1'
env['TIKTOKEN_CACHE_DIR']=str(Path.home()/'AppData/Local/Temp/data-gym-cache')
os.environ.update(env)
client=OpenAI(api_key=env['OPENAI_API_KEY'],base_url=env['OPENAI_API_BASE'],timeout=300,max_retries=5)
enc=tiktoken.get_encoding('cl100k_base')
def size(s): return len(enc.encode(s,disallowed_special=()))
def sha(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()
def append(p,obj):
    with p.open('a',encoding='utf-8') as f: f.write(json.dumps(obj,ensure_ascii=False)+'\n')
def words(s): return set(re.findall(r'[A-Za-z_][A-Za-z_0-9]{2,}',s.lower()))

cases=sorted((workspace/'数据集/cases').rglob('case.json'))
assert len(cases)==48
trace=out/'stage1_trace.jsonl'
done={}
if trace.exists():
    for line in trace.read_text(encoding='utf-8').splitlines():
        r=json.loads(line)
        if r.get('status')=='complete': done[r['id']]=r
records=[]
for path in cases:
    metadata=json.loads((path.parent/'label.json').read_text(encoding='utf-8'))
    label={'positive':1,'negative':0}[metadata['label']]
    case=preprocess_cases.prepare(path)
    old,new,test=(case[k] for k in ('old_product','new_product','old_test'))
    original_hash=sha(old+'\0'+new+'\0'+test)
    if case['case_id'] in done:
        assert done[case['case_id']]['source_sha256']==original_hash
        assert done[case['case_id']]['label']==label
        continue
    # Keep whole changed hunks, prioritizing identifiers also used by the harness.
    # Record all omissions. Large cases cannot fit in one request unchanged.
    hunks=case['production_hunks_data']
    selected=list(range(len(hunks)))
    def render(indices):
        return tuple('\n\n'.join(f"// {hunks[i]['path']} {hunks[i]['header']}\n"+hunks[i][side]
                                for i in sorted(indices)) for side in ('old','new'))
    budget=24000
    if size(old)+size(new)+size(test)>budget:
        if size(test)>budget-1000: raise RuntimeError(f"{case['case_id']}: harness exceeds input budget")
        terms=words(test)
        ranked=sorted(selected,key=lambda i:(-len(terms & words(hunks[i]['old']+' '+hunks[i]['new'])),i))
        selected=[]
        for i in ranked:
            a,b=render(selected+[i])
            if size(a)+size(b)+size(test)<=budget: selected.append(i)
        if not selected: raise RuntimeError(f"{case['case_id']}: no complete hunk fits")
        old,new=render(selected)
    system=author.SYSTEM_MESSAGE_POSITIVE if label else author.SYSTEM_MESSAGE_NEGATIVE
    prompt=(author.HUMAN_MESSAGE_TEMPLATE_CONTENT+
            f'\n<old_prod>\n{old}\n</old_prod>\n<new_prod>\n{new}\n</new_prod>\n<old_test>\n{test}\n</old_test>')
    print('Stage 1',case['case_id'],flush=True)
    valid=False
    for attempt in range(4):
        extra='' if attempt==0 else '\nReturn only one concise principle inside <experience> tags. Avoid extended analysis.'
        response=client.chat.completions.create(model=model,temperature=0,max_tokens=4096 if attempt==0 else 16384,
            messages=[{'role':'system','content':system},{'role':'user','content':prompt+extra}])
        choice=response.choices[0]; raw=choice.message.content or ''
        exp=author.EXPERIENCE_REGEX.search(raw)
        valid=choice.finish_reason=='stop' and exp and exp.group(1).strip()
        if valid: break
        print('Retry incomplete',case['case_id'],attempt+1,choice.finish_reason,flush=True)
    item=dict(id=case['case_id'],label=label,source_sha256=original_hash,
              selected_hunks=sorted(selected),total_hunks=len(hunks),
              finish_reason=choice.finish_reason,status='complete' if valid else 'pending',
              experience=exp.group(1).strip() if valid else '',response=raw)
    append(trace,item)
    if not valid: raise RuntimeError(f"Invalid experience for {case['case_id']}; rerun to retry")
    done[case['case_id']]=item
assert len(done)==48
raw_csv=out/'stage1_raw_experiences.csv'
with raw_csv.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['Project Name','Commit ID','Sample ID','Label','Experience'])
    w.writeheader()
    for key,r in sorted(done.items()):
        w.writerow({'Project Name':'C48','Commit ID':'local','Sample ID':key,
                    'Label':r['label'],'Experience':r['experience']})
audit={'samples':len(done),'positive':sum(r['label']==1 for r in done.values()),
       'negative':sum(r['label']==0 for r in done.values()),
       'cases_with_omitted_hunks':[k for k,r in done.items() if len(r['selected_hunks'])<r['total_hunks']],
       'model':model,'stage3':'not run; awaiting independent test set'}
(out/'stage1_audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
if not (out/'stage2/final_positive_experiences.csv').exists() or not (out/'stage2/final_negative_experiences.csv').exists():
    subprocess.run([sys.executable,'-u',str(root/'identification-deepseek-2026-12-14/stage2_resumable.py'),
                    str(raw_csv),str(out/'stage2'),'--llm-model',model],env=env,check=True)
print('STAGES 1 AND 2 COMPLETE. Awaiting independent test dataset.',flush=True)
