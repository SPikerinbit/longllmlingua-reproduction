"""Post-hoc, gold-blind compression audit. Does not load any model or rerun compression."""
import json,hashlib,time,re,string,csv,math,sys
from pathlib import Path
import sentencepiece as spm
from rank_bm25 import BM25Okapi
BASE=Path(__file__).parent;P=BASE/'final-validated'
def load(n):return json.loads((P/n).read_text())
def sha(text):return hashlib.sha256(text.encode('utf-8')).hexdigest()
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def norm(s):return ' '.join(re.sub(r'\b(a|an|the)\b',' ',''.join(ch for ch in s.lower() if ch not in string.punctuation)).split())
def words(s):return re.findall(r'\w+',s.casefold(),flags=re.UNICODE)
def dump(n,x):(P/n).write_text(json.dumps(x,ensure_ascii=False,indent=2))
src=load('nq-input.json');visible={'question':src['question'],'documents':[{'title':d['title'],'text':d['text']} for d in src['item']['ctxs']]}
dump('visible-input.json',visible)
tok=spm.SentencePieceProcessor(model_file=str(BASE/'mistral-tokenizer-from-gguf.model'))
def ids(s):return tok.encode(s)
def count(s):return len(ids(s))
context=src['context'];natural='\n\n'.join(context);n=count(natural)
trace=[json.loads(l) for l in (P/'scoring-trace.jsonl').read_text().splitlines()]
rank_starts=[i for i,t in enumerate(trace) if i>=2 and t['condition_mode']=='after' and trace[i-1]['condition_mode']!='after']
# Meanings of cache markers are audited independently from their superficial shapes.
cached=[];branch_prev={}
for i,t in enumerate(trace):
    if i<2 or t['condition_mode']!='none':continue
    # Fine-stage alternates question-conditioned and self-conditioned forwards.
    # Use leading question token ID to separate branches, not gold annotations.
    branch=t['input_ids'][:2].__repr__();past=t['past_length'];old=branch_prev.get(branch)
    if past:
        assert old is not None
        same=sum(1 for _ in [])
        common=0
        for a,b in zip(old,t['input_ids']):
            if a!=b:break
            common+=1
        assert common>=past,(t['call'],common,past)
        assert t['loss_tokens']==len(t['input_ids'])-past-1
        cached.append({'call':t['call'],'past_length':past,'shared_prefix_with_previous_same_branch':common,'continuation_changed':old[past:]!=t['input_ids'][past:],'actual_backend_reused_prefix':t['llama_cpp_reused_prefix'],'full_prefix_fresh_evaluation':t['llama_cpp_reused_prefix']==0})
    branch_prev[branch]=t['input_ids']
dump('cache-contract-audit.json',{'cached_forward_checks':cached,'all_checked_prefixes_unchanged':True,'all_cached_calls_fresh_backend':all(x['full_prefix_fresh_evaluation'] for x in cached),'independent_changed_continuation_numerical_AB':load('changed-continuation-check.json'),'unsupported':'cross-window cache surgery; batches; padding'})
# Ranking is computed without any gold field; aliases are read ONLY for post-hoc assessment below.
docs=visible['documents'];bm=BM25Okapi([words(d['title']+' '+d['text']) or [''] for d in docs],k1=1.5,b=0.75);scores=bm.get_scores(words(visible['question']));stable=[sha(d['title']+'\n'+d['text']) for d in docs];ranked=sorted(range(len(docs)),key=lambda i:(-float(scores[i]),stable[i]))
def baseline(budget):
    start=time.perf_counter();chosen={};clipped=[]
    def render():return '\n\n'.join(f'Document [{i+1}](Title: {d["title"]}) {d["text"]}' for i,d in sorted(chosen.items()))
    for i in ranked:
        chosen[i]=dict(docs[i])
        if count(render())<=budget:continue
        parts=docs[i]['text'].split();lo,hi=0,len(parts)
        while lo<hi:
            mid=(lo+hi+1)//2;chosen[i]['text']=' '.join(parts[:mid])
            if count(render())<=budget:lo=mid
            else:hi=mid-1
        chosen[i]['text']=' '.join(parts[:lo])
        while lo>0 and count(render())>budget:
            lo-=1;chosen[i]['text']=' '.join(parts[:lo])
        if lo==0:del chosen[i];continue
        clipped.append(i);break
    out=render();assert count(out)<=budget
    return {'text':out,'input_tokens':n,'output_tokens':count(out),'budget':budget,'actual_ratio':n/count(out),'selected_document_indices_zero_based':sorted(chosen),'clipped_document_indices_zero_based':clipped,'seconds':time.perf_counter()-start,'ranking':[{'index':i,'score':float(scores[i])} for i in ranked],'output_sha256':sha(out),'output_ids':ids(out),'method':'isolated-bm25-context-prefix-v1','k1':1.5,'b':0.75}
rows=[];results=[];snippets=[]
aliases=src['item']['answers'] # POST-HOC ONLY, never supplied to BM25 ranking or LLM compression.
for ratio in [2,4]:
    f=P/f'longllmlingua-{ratio}x.json'
    if not f.exists():continue
    raw=json.loads(f.read_text());text=raw['result']['compressed_prompt'];actual=count(text);assert ids(text)==raw['output_ids']
    # Recheck exact corpus and no dropped/truncated input document before compression.
    assert len(context)==20 and all(d['text'] in s for d,s in zip(docs,context))
    b=baseline(math.floor(n/ratio));b['gold_alias_retained_posthoc']=any(norm(a) and norm(a) in norm(b['text']) for a in aliases);dump(f'bm25-mistral-{ratio}x.json',b)
    # Same actual output-token envelope is a second fair diagnostic when soft target misses.
    matched=baseline(actual);matched['gold_alias_retained_posthoc']=any(norm(a) and norm(a) in norm(matched['text']) for a in aliases);dump(f'bm25-matched-{ratio}x.json',matched)
    k=0 if ratio==2 else 1
    begin=rank_starts[k];end=rank_starts[k+1] if k+1<len(rank_starts) else len(trace)
    calls=trace[begin:end];ranking=[t for t in calls if t['condition_mode']=='after'];fine=[t for t in calls if t['condition_mode']=='none']
    record={'method':f'LongLLMLingua {ratio}x / Mistral7B Q4_K_M CPU','input_tokens_context_only':n,'output_tokens_context_only':actual,'actual_context_only_ratio':n/actual,'context_only_target_budget':math.floor(n/ratio),'soft_budget_overrun_context_only':max(0,actual-math.floor(n/ratio)),'raw_reference_origin_tokens':raw['result']['origin_tokens'],'raw_reference_compressed_tokens':raw['result']['compressed_tokens'],'wall_seconds':raw['seconds'],'ranking_forward_seconds':sum(t['forward_seconds'] for t in ranking),'fine_forward_seconds':sum(t['forward_seconds'] for t in fine),'ranking_calls':len(ranking),'fine_calls':len(fine),'scoring_tokens_total':sum(t['evaluated_tokens'] for t in calls),'scoring_max_context_tokens':max(t['input_tokens'] for t in calls),'peak_rss_kib':raw['peak_rss_kib'],'output_sha256':sha(text),'visible_input_sha256':sha(canonical(visible)),'gold_alias_retained_posthoc':any(norm(a) and norm(a) in norm(text) for a in aliases),'gold_aliases':aliases,'selected_document_indices_zero_based':raw['context_used'],'no_reader_QA_or_EM':True,'tokenizer':'Mistral SentencePiece extracted from exact GGUF, 21 actual llama.cpp input sequences matched exactly','budget_note':'Context-only ruler for fair comparison; reference origin includes question and its rate setup counts BOS on individual segments. Soft target is NOT clipped or altered.'}
    results.append(record)
    for name,rr in [('LongLLMLingua',record),('BM25 target',b),('BM25 matched',matched)]:
        rows.append({'method':name,'ratio_condition':ratio,'input_tokens':n,'output_tokens':actual if name=='LongLLMLingua' else rr['output_tokens'],'budget':math.floor(n/ratio) if name=='LongLLMLingua' else rr['budget'],'actual_ratio':n/actual if name=='LongLLMLingua' else rr['actual_ratio'],'seconds':raw['seconds'] if name=='LongLLMLingua' else rr['seconds'],'gold_alias_retained_posthoc':rr['gold_alias_retained_posthoc']})
    # Illustrative excerpt, chosen only AFTER frozen compression; no input was selected using gold.
    start=next((text.casefold().find(a.casefold()) for a in aliases if a.casefold() in text.casefold()),0);start=max(0,start-100)
    snippets.append({'ratio':ratio,'question':visible['question'],'source_excerpt':docs[0]['text'][:320],'compressed_excerpt':text[start:start+360],'excerpt_is_posthoc_illustration_only':True,'full_output_file':f.name,'output_sha256':sha(text)})
dump('comparison-analysis.json',{'question_count':1,'document_count':20,'visible_input_sha256':sha(canonical(visible)),'context_text_sha256':sha(natural),'context_input_ids_sha256':sha(canonical(ids(natural))),'context_input_tokens':n,'natural_prompt_with_question_tokens':count(natural+'\n\n'+visible['question']),'source_input_untouched':True,'results':results,'warnings':['Additional quantized Mistral condition, not original Llama2 checkpoint','Single fixed first item; no population accuracy inference','No reader generation or QA EM','Mistral token budgets are not directly comparable to historical DeepSeek-tokenizer tables','Actual natural 20-document corpus is complete; internal document filtering is the official algorithm','Input answers and gold flags not supplied to compression/ranking; only post-hoc string retention uses answer aliases']})
dump('ppt-case-excerpts.json',snippets)
if rows:
    with (P/'ppt-results-table.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print(json.dumps({'completed_cases':len(results),'context_tokens':n,'summary_file':str(P/'comparison-analysis.json'),'cached_changed_continuation_checks':len(cached)},ensure_ascii=False))
