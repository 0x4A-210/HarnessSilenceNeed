"""Resume transfer, handling long entries in chunks, then evaluate both arms."""
import csv, hashlib, json, os
from pathlib import Path
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
import transfer_experiences as transfer
import evaluate_cases as evaluation

here=Path(__file__).resolve().parent
root=here.parent
source=here/'experiences/java'
old=here/'transferred_experiences/trace.jsonl'
out=here/'runs'
dest=out/'c_transferred'
dest.mkdir(parents=True,exist_ok=True)
model='deepseek/deepseek-v4.1-flash'
os.environ['OPENAI_API_KEY']=os.environ['SMARTBRAIN_API_KEY']
os.environ['OPENAI_API_BASE']='https://api.360.cn/v1'
def sha(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()
def load(p):
    return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x.strip()] if p.exists() else []
def append(p,obj):
    with p.open('a',encoding='utf-8') as f: f.write(json.dumps(obj,ensure_ascii=False)+'\n')
def chunks(text, limit=800):
    parts=[]; remaining=text
    while len(remaining)>limit:
        cut=max(remaining.rfind('\n',0,limit),remaining.rfind(' ',0,limit))
        if cut<limit//2: cut=limit
        parts.append(remaining[:cut]); remaining=remaining[cut:]
    if remaining: parts.append(remaining)
    return parts
previous={(x['polarity'],x['index']):x for x in load(old)}
trace=dest/'trace.jsonl'
done={(x['polarity'],x['index']):x for x in load(trace)}
partial=dest/'chunks.jsonl'
pieces={(x['polarity'],x['index'],x['part'],x['source_sha256']):x['text'] for x in load(partial)}
llm=ChatOpenAI(model=model,temperature=0,max_tokens=16384,request_timeout=300,max_retries=6)
def translate_part(pol,i,j,part,depth=0):
    pk=(pol,i,j,sha(part))
    if pk in pieces: return pieces[pk]
    print(f'Transfer {pol} {i+1} part {j}',flush=True)
    response=llm.invoke([SystemMessage(content=transfer.SYSTEM_PROMPT),
        HumanMessage(content=f'Source polarity: {pol}\\nSource experience excerpt:\\n{part}')])
    if response.response_metadata.get('finish_reason')!='stop' or not response.content.strip():
        if depth>=5 or len(part)<100:
            raise RuntimeError(f'Incomplete chunk {pk[:3]}')
        mid=len(part)//2
        space=part.rfind(' ',0,mid)
        if space>mid//2: mid=space
        return (translate_part(pol,i,f'{j}.0',part[:mid],depth+1)+'\n'+
                translate_part(pol,i,f'{j}.1',part[mid:],depth+1))
    pieces[pk]=response.content.strip()
    append(partial,dict(polarity=pol,index=i,part=j,source_sha256=sha(part),text=pieces[pk]))
    return pieces[pk]
(dest/'transfer_prompt.txt').write_text(transfer.SYSTEM_PROMPT+'\n',encoding='utf-8')
for pol in ('positive','negative'):
    name=f'final_{pol}_experiences.csv'
    rows=transfer.read_rows(source/name)
    for i,row in enumerate(rows):
        key=(pol,i); text=row['Final Experience']; h=sha(text)
        if key in done:
            assert done[key]['source_sha256']==h
            continue
        if key in previous:
            item=previous[key]; assert item['source_sha256']==h
        else:
            result=[]
            for j,part in enumerate(chunks(text)):
                result.append(translate_part(pol,i,j,part))
            item=dict(polarity=pol,index=i,source_sha256=h,transferred='\n'.join(result),
                      finish_reason='stop',model=model)
        append(trace,item); done[key]=item
    with (dest/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['Label Type','Final Experience']); w.writeheader()
        for i,row in enumerate(rows):
            w.writerow({'Label Type':row['Label Type'],'Final Experience':done[pol,i]['transferred']})
