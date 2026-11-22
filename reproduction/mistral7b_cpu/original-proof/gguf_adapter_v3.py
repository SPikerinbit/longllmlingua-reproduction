"""CPU GGUF scoring adapter for unchanged pinned LongLLMLingua algorithm.
Not an original-checkpoint reproduction. Only single unpadded sequences, <=n_ctx.
Returned legacy-cache-shaped tensors contain token IDs (not attention KV).
The backend recomputes/reuses its own true llama.cpp KV by longest common prefix;
this preserves ordinary causal per-token losses, not cross-window KV surgery.
"""
import sys, time, json
from pathlib import Path
import numpy as np
import torch
import sentencepiece as spm
sys.path.insert(0,str(Path(__file__).parent/'pinned'))
from llmlingua.prompt_compressor import PromptCompressor

class Batch(dict):
    def __getattr__(self,k): return self[k]

class GGUFTokenizer:
    def __init__(self,llm):
        self.llm=llm
        # HF-compatible SentencePiece decode is essential for upstream prefix matching.
        # Raw llama.cpp detokenize leaves a dummy leading space without BOS.
        self.decoder=spm.SentencePieceProcessor(model_file=str(Path(__file__).parent/'mistral-tokenizer-from-gguf.model'))
    def encode(self,text,add_special_tokens=False):
        return self.llm.tokenize(text.encode('utf-8'),add_bos=add_special_tokens,special=True)
    def decode(self,ids,**kwargs):
        if isinstance(ids,torch.Tensor):ids=ids.tolist()
        return self.decoder.decode(list(map(int,ids)))
    def batch_decode(self,rows,**kwargs):return [self.decode(r) for r in rows]
    def __call__(self,text,return_tensors=None,add_special_tokens=True,**kwargs):
        ids=self.encode(text,add_special_tokens)
        if return_tensors=='pt':return Batch(input_ids=torch.tensor([ids],dtype=torch.long),attention_mask=torch.ones((1,len(ids)),dtype=torch.long))
        return Batch(input_ids=ids,attention_mask=[1]*len(ids))

class GGUFCompressor(PromptCompressor):
    def __init__(self,llm,trace_path):
        # Initialize only state used by pinned LLMLingua-v1. Avoid any HF weight load.
        self.llm=llm;self.model_name='Mistral-7B-v0.1-Q4_K_M';self.device='cpu'
        self.use_llmlingua2=False;self.use_slingua=False;self.retrieval_model=None
        self.retrieval_model_name=None;self.open_api_config={};self.cache_bos_num=10
        self.prefix_bos_num=100;self.tokenizer=GGUFTokenizer(llm)
        self.oai_tokenizer=self.tokenizer # Explicit single Mistral ruler, NOT project DeepSeek ruler.
        self.context_idxs=[];self.max_position_embeddings=llm.n_ctx()
        self.trace_path=Path(trace_path);self.calls=0;self.evaluated_tokens=0
        self.last_rank_results=[];self.last_context_used=[];self.last_dynamic_ratio=[]
    def losses(self,ids,reset=False):
        assert 1<len(ids)<=self.max_position_embeddings,(len(ids),self.max_position_embeddings)
        old=self.llm._input_ids.tolist();common=0
        if not reset:
            for a,b in zip(old,ids):
                if a!=b:break
                common+=1
        # Ensure at least final position is evaluated, preserving all preceding scores.
        common=min(common,len(ids)-1)
        self.llm.n_tokens=common
        t=time.perf_counter();self.llm.eval(ids[common:]);elapsed=time.perf_counter()-t
        z=self.llm._scores[:len(ids)-1]
        result=np.empty(len(ids)-1,dtype=np.float32)
        for a in range(0,len(result),64):
            b=min(a+64,len(result));v=z[a:b].astype(np.float64)
            m=v.max(axis=1);result[a:b]=m+np.log(np.exp(v-m[:,None]).sum(axis=1))-v[np.arange(b-a),np.array(ids[a+1:b+1])]
        assert np.isfinite(result).all(), "Non-finite causal NLL"
        self.evaluated_tokens+=len(ids)-common
        return result,elapsed,common
    def get_ppl(self,text,granularity='sentence',input_ids=None,attention_mask=None,past_key_values=None,return_kv=False,end=None,condition_mode='none',condition_pos_id=0):
        if input_ids is None:
            batch=self.tokenizer(text,return_tensors='pt');input_ids=batch.input_ids;attention_mask=batch.attention_mask
        assert input_ids.shape[0]==1 and bool((attention_mask==1).all()),'Only one unpadded sequence supported'
        past_length=0 if past_key_values is None else past_key_values[0][0].shape[2]
        end=input_ids.shape[1] if end is None else min(end,input_ids.shape[1])
        assert end<=self.max_position_embeddings,'Cross-window cache cropping deliberately unsupported'
        ids=input_ids[0,:end].tolist()
        if past_key_values is not None:
            cached=past_key_values[0][0].flatten().long().tolist()
            assert cached==ids[:past_length], 'Legacy cache prefix changed unexpectedly'
        loss,seconds,reused=self.losses(ids)
        # Match original get_ppl: response logits start at past_length; last prediction is discarded.
        loss=torch.from_numpy(loss[past_length:].copy())
        if condition_mode=='before':loss=loss[:condition_pos_id]
        elif condition_mode=='after':loss=loss[condition_pos_id:]
        marker=input_ids[:,:end].clone().reshape(1,1,end,1)
        self.calls+=1
        with self.trace_path.open('a') as f:f.write(json.dumps({'call':self.calls,'input_tokens':len(ids),'past_length':past_length,'llama_cpp_reused_prefix':reused,'evaluated_tokens':len(ids)-reused,'forward_seconds':seconds,'loss_tokens':len(loss),'condition_mode':condition_mode,'condition_pos_id':condition_pos_id,'input_ids':ids,'returned_nll':loss.tolist(),'mean_returned_nll':float(loss.mean()) if len(loss) else None})+'\n')
        print(f'get_ppl call={self.calls} tokens={len(ids)} reused={reused} loss={len(loss)} sec={seconds:.3f}',flush=True)
        res=loss.mean() if granularity=='sentence' else loss
        return (res,[[marker,marker.clone()]]) if return_kv else res
    def get_rank_results(self,*args,**kwargs):
        r=super().get_rank_results(*args,**kwargs);self.last_rank_results=list(r);return r
    def control_context_budget(self,*args,**kwargs):
        context,ratios,used=super().control_context_budget(*args,**kwargs)
        self.last_context_used=list(used);self.last_dynamic_ratio=list(ratios)
        return context,ratios,used
