import sys,os,json,re,csv
from pathlib import Path
base=Path(__file__).resolve().parent
arms=['original','transferred','transferred_answer_first']
def verify():
    labels=json.loads((base/'labels.json').read_text())
    assert len(labels)==48 and sum(v=='positive' for v in labels.values())==24
    assert set(labels)=={p.stem for p in (base/'selected_inputs').glob('V3-*.json')}
    for name in arms:
        folder=base/'results'/name
        rows=[json.loads(s) for s in (folder/'predictions.jsonl').read_text(encoding='utf8').splitlines()]
        assert len(rows)==48 and {r['case_id'] for r in rows}==set(labels)
        counts=dict.fromkeys(['tp','fp','fn','tn'],0)
        for row in rows:
            pred=re.search(r'\b(yes|no)\b',row['response'],re.I)[1].lower()=='yes'
            assert pred==row['prediction']
            correct=pred==(labels[row['case_id']]=='positive')
            counts[('t' if correct else 'f')+('p' if pred else 'n')]+=1
        saved=json.loads((folder/'metrics.json').read_text())
        assert all(saved[k]==v for k,v in counts.items())
        t,f,n,z=counts.values()
        print(name,counts,'F1',format(2*t/(2*t+f+n),'.2%'))
if __name__=='__main__':
    if len(sys.argv)==1:
        verify()
    else:
        name=sys.argv[1]
        if name not in arms:sys.exit(str(arms))
        os.environ['OPENAI_API_KEY']=os.environ['SMARTBRAIN_API_KEY']
        os.environ['OPENAI_API_BASE']='https://api.360.cn/v1'
        import evaluate_cases as e
        if name==arms[-1]:
            import stage3_answer_first as new
            e.get_prediction_from_llm=new.get_prediction_from_llm
            e.PendingPredictionError=new.PendingPredictionError
        exp=base/'experiences'/('java' if name=='original' else 'cpp')
        assert all(e.load_experiences_from_csv(exp/f'final_{k}_experiences.csv') for k in ['positive','negative'])
        verify()
        e.run(None,exp,base/'runs'/name)
