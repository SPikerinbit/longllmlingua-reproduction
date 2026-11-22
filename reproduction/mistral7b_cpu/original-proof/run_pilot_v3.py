import os,json,time,hashlib,gzip,resource,sys,platform,datetime,fcntl
from pathlib import Path
_RUN_LOCK=(Path(__file__).parent/"model-run.lock").open("a+")
fcntl.flock(_RUN_LOCK.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
_RUN_LOCK.seek(0);_RUN_LOCK.truncate();_RUN_LOCK.write(str(os.getpid()));_RUN_LOCK.flush()
from pathlib import Path
os.environ.update(OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',MKL_NUM_THREADS='2',TOKENIZERS_PARALLELISM='false')
import numpy as np,torch,psutil,threading
def reserve_guard():
    while True:
        if psutil.virtual_memory().available<3*1024**3:
            print('SAFETY_STOP: MemAvailable below 3GiB reserve',flush=True);os._exit(75)
        time.sleep(1)
threading.Thread(target=reserve_guard,daemon=True).start()
from llama_cpp import Llama,llama_print_system_info,__version__ as llama_version
from gguf_adapter_v3 import GGUFCompressor
BASE=Path(__file__).parent;P=BASE/'final-validated';P.mkdir(exist_ok=True);torch.set_num_threads(2);torch.manual_seed(42);np.random.seed(42)
def json_default(obj):
    if isinstance(obj,torch.Tensor):return obj.tolist()
    if isinstance(obj,np.ndarray):return obj.tolist()
    if isinstance(obj,np.generic):return obj.item()
    if isinstance(obj,Path):return str(obj)
    raise TypeError(type(obj).__name__)
def save_text(n,text):
    temp=P/(n+'.tmp')
    with temp.open('w') as f:f.write(text);f.flush();os.fsync(f.fileno())
    temp.replace(P/n)
def save(n,d):
    text=json.dumps(d,ensure_ascii=False,indent=2,default=json_default,allow_nan=False)
    save_text(n,text)
mem=psutil.virtual_memory();assert mem.available>7.8*1024**3,('Wait for >=7.8GiB available',mem.available/1024**3)
t=time.perf_counter()
llm=Llama(model_path=str(BASE/'mistral-7b-v0.1.Q4_K_M.gguf'),n_ctx=4096,n_batch=128,n_ubatch=64,n_threads=2,n_threads_batch=2,n_gpu_layers=0,logits_all=True,seed=42,verbose=True,use_mmap=True)
load_seconds=time.perf_counter()-t
c=GGUFCompressor(llm,P/'scoring-trace.jsonl')
info={'time_shanghai':str(datetime.datetime.now()),'model_parameters':7241732096,'model':'Mistral-7B-v0.1-Q4_K_M','llama_cpp_python':llama_version,'torch':torch.__version__,'python':platform.python_version(),'backend_system_info':llama_print_system_info().decode(),'load_seconds':load_seconds,'cpu_threads':2,'n_ctx':4096,'n_batch':128,'n_ubatch':64,'gpu_layers':0,'logits_all':True,'rss_after_load_bytes':psutil.Process().memory_info().rss,'available_after_load_bytes':psutil.virtual_memory().available,'upstream_commit':'5a4c78ae18ab17a98cf997e8259354e546081d64'}
save('runtime.json',info);print('MODEL_LOADED',info,flush=True)
# Test real logits, causal next-token shift, torch CE equality, repeatability and legacy slicing.
text='The first Nobel Prize in Physics was awarded in 1901 to Wilhelm Conrad Röntgen.'
ids=c.tokenizer.encode(text,True);loss,seconds,_=c.losses(ids,reset=True)
logits=torch.from_numpy(llm._scores[:len(ids)-1].copy());ce=torch.nn.functional.cross_entropy(logits,torch.tensor(ids[1:]),reduction='none').numpy()
error=float(np.max(np.abs(loss-ce)));assert error<1e-4,error
repeat,repeat_sec,_=c.losses(ids,reset=True);repeat_error=float(np.max(np.abs(loss-repeat)));assert repeat_error<1e-4
batch=c.tokenizer(text,return_tensors='pt');full,cache=c.get_ppl('', 'token',batch.input_ids,batch.attention_mask,return_kv=True)
cut=7;cache=[[cache[0][0][:,:,:cut],cache[0][1][:,:,:cut]]]
part,_=c.get_ppl('','token',batch.input_ids,batch.attention_mask,past_key_values=cache,return_kv=True)
cache_error=float(torch.max(torch.abs(part-full[cut:])));assert cache_error<1e-4
save('token-loss-check.json',{'text':text,'input_ids':ids,'loss':loss.tolist(),'mean_nll':float(loss.mean()),'ppl':float(np.exp(loss.mean())),'forward_seconds':seconds,'tokens_per_second':len(ids)/seconds,'numpy_vs_torch_ce_max_abs':error,'reset_repeat_max_abs':repeat_error,'legacy_slice_max_abs':cache_error,'real_logits_shape':list(logits.shape),'finite_logits':bool(torch.isfinite(logits).all()),'finite_losses':bool(np.isfinite(loss).all())})
print('NLL_CHECK_PASSED',seconds,len(ids),flush=True)
# Independent changed-continuation cached-vs-fresh numerical check on the SAME loaded model.
trace_orig=c.trace_path;c.trace_path=P/'changed-continuation-trace.jsonl';calls_before=c.calls
text_a='The capital of France is Paris. It is known for art.'
text_b='The capital of France is Lyon. It is known for food.'
ba=c.tokenizer(text_a,return_tensors='pt');bb=c.tokenizer(text_b,return_tensors='pt')
common=0
for aa,bbb in zip(ba.input_ids[0].tolist(),bb.input_ids[0].tolist()):
    if aa!=bbb:break
    common+=1
cut=max(1,common-1)
_,ca=c.get_ppl('', 'token',ba.input_ids,ba.attention_mask,return_kv=True)
ca=[[ca[0][0][:,:,:cut],ca[0][1][:,:,:cut]]]
changed=c.get_ppl('', 'token',bb.input_ids,bb.attention_mask,past_key_values=ca)
llm.reset()
fresh=c.get_ppl('', 'token',bb.input_ids,bb.attention_mask)
delta=float(torch.max(torch.abs(changed-fresh[cut:])));assert delta<1e-4,delta
save('changed-continuation-check.json',{'prefix_tokens':cut,'text_a':text_a,'text_b':text_b,'input_a':ba.input_ids.tolist(),'input_b':bb.input_ids.tolist(),'cached_changed_loss':changed.tolist(),'fresh_changed_loss':fresh[cut:].tolist(),'max_abs_difference':delta,'same_loaded_model':True})
c.trace_path=trace_orig;c.calls=calls_before;llm.reset()
print('CHANGED_CONTINUATION_CHECK_PASSED',delta,flush=True)

with gzip.open('/workspace/g14-local-main/repo/data/raw/nq-open-20_total_documents_gold_at_0.jsonl.gz','rt') as f:item=json.loads(next(f))
# Complete real 20-document first NQ item, unchanged document texts and order.
context=[f'Document [{i+1}](Title: {d["title"]}) {d["text"]}' for i,d in enumerate(item['ctxs'])]
save('nq-input.json',{'dataset':'nq-open-20_total_documents_gold_at_0.jsonl.gz','record_index':0,'item':item,'context':context,'question':item['question']})
origin='\n\n'.join(context);print('NQ_INPUT_TOKENS',len(c.tokenizer.encode(origin)),flush=True)
# Validate the string/token boundary contract used by unchanged upstream question conditioning.
prefix=item['question']+'\n\n'
joined_ids=c.tokenizer(prefix+context[0][:100],add_special_tokens=False).input_ids
start=c.get_prefix_length(prefix,context[0])
assert c.tokenizer.decode(joined_ids[:start])==prefix, 'Question prefix round-trip failed'
assert start==len(c.tokenizer.encode(prefix)),('Unexpected context tokens consumed by prefix',start,len(c.tokenizer.encode(prefix)))
for sentence in [item['question'],context[0][:200],'A sentence.\n\nAnother sentence.']:
    assert c.tokenizer.decode(c.tokenizer.encode(sentence))==sentence, 'HF-compatible decode round-trip failed'
save('prefix-semantics-check.json',{'prefix':prefix,'matched_prefix_tokens':start,'expected_prefix_tokens':len(c.tokenizer.encode(prefix)),'decoded_prefix':c.tokenizer.decode(joined_ids[:start]),'no_context_tokens_consumed':True,'decoder':'Exact GGUF-vocabulary SentencePiece, HF-compatible dummy-prefix removal'})
print('PREFIX_SEMANTICS_CHECK_PASSED',start,flush=True)

results=[]
for ratio in [2,4]:
    cfg=dict(context=context,instruction='',question=item['question'],rate=1/ratio,target_token=-1,iterative_size=200,use_sentence_level_filter=False,use_context_level_filter=True,use_token_level_filter=True,context_budget='+100',condition_in_question='after',reorder_context='original',dynamic_context_compression_ratio=0.3,condition_compare=True,rank_method='longllmlingua',concate_question=False)
    started=time.perf_counter();before=c.evaluated_tokens
    result=c.compress_prompt(**cfg);elapsed=time.perf_counter()-started
    # Save irreplaceable text atomically BEFORE tokenization or metadata.
    save_text(f'compressed-{ratio}x.txt',result['compressed_prompt'])
    output_ids=c.tokenizer.encode(result['compressed_prompt'])
    save(f'core-result-{ratio}x.json',{'ratio_target':ratio,'result':result,'output_ids':output_ids,'seconds':elapsed})
    row={'ratio_target':ratio,'config':{k:v for k,v in cfg.items() if k!='context'},'result':result,'seconds':elapsed,'model_tokens_evaluated':c.evaluated_tokens-before,'rank_results':c.last_rank_results,'context_used':c.last_context_used,'dynamic_ratios':c.last_dynamic_ratio,'output_ids':output_ids,'gold_answer_strings':item['answers'],'gold_string_retained':any(a.casefold() in result['compressed_prompt'].casefold() for a in item['answers']),'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'available_memory_bytes':psutil.virtual_memory().available,'notes':'Single-case backend feasibility. Mistral 7B Q4 not original Llama2. Mistral token ruler, soft budget, no QA inference or EM claim.'}
    results.append(row);save(f'longllmlingua-{ratio}x.json',row);save('pilot-results.json',results)
    print('COMPRESSION_DONE',ratio,elapsed,result['origin_tokens'],result['compressed_tokens'],flush=True)
    assert psutil.virtual_memory().available>3*1024**3,'Reserve below 3GiB; stop before further work'
# Re-read durable files before declaring success, independent of in-memory rows.
for r in [2,4]:
    core=json.loads((P/f'core-result-{r}x.json').read_text());row=json.loads((P/f'longllmlingua-{r}x.json').read_text());txt=(P/f'compressed-{r}x.txt').read_text()
    assert txt and txt==core['result']['compressed_prompt']==row['result']['compressed_prompt']
    assert c.tokenizer.encode(txt)==core['output_ids']==row['output_ids']
llm.close()
save('SUCCESS.json',{'completed_time_shanghai':str(datetime.datetime.now()),'completed_conditions':[2,4],'questions':1,'documents_per_question':20,'model':'Mistral-7B-v0.1 Q4_K_M','no_reader_QA_or_EM':True,'files_validated':True,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
print('ALL_DONE',flush=True)
