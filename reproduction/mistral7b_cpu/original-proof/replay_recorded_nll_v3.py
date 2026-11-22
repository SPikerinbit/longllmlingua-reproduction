"""Independent no-model deterministic replay of unchanged official algorithm from real saved NLL."""
import sys,json,hashlib
from pathlib import Path
import torch,sentencepiece as spm
BASE=Path(__file__).parent;P=BASE/'final-validated';sys.path.insert(0,str(BASE/'pinned'))
from llmlingua.prompt_compressor import PromptCompressor
from gguf_adapter_v3 import Batch
class Tokenizer:
    def __init__(self):self.sp=spm.SentencePieceProcessor(model_file=str(BASE/'mistral-tokenizer-from-gguf.model'))
    def encode(self,text,add_special_tokens=False):return self.sp.encode(text,add_bos=add_special_tokens)
    def decode(self,ids,**kwargs):return self.sp.decode(ids.tolist() if isinstance(ids,torch.Tensor) else list(map(int,ids)))
    def batch_decode(self,rows,**kwargs):return [self.decode(r) for r in rows]
    def __call__(self,text,return_tensors=None,add_special_tokens=True,**kwargs):
        ids=self.encode(text,add_special_tokens)
        if return_tensors=='pt':return Batch(input_ids=torch.tensor([ids],dtype=torch.long),attention_mask=torch.ones((1,len(ids)),dtype=torch.long))
        return Batch(input_ids=ids,attention_mask=[1]*len(ids))
class Replay(PromptCompressor):
    def __init__(self,trace):
        self.tokenizer=Tokenizer();self.oai_tokenizer=self.tokenizer;self.device='cpu';self.model_name='recorded-real-7b-nll-replay';self.use_llmlingua2=False;self.use_slingua=False;self.retrieval_model=None;self.retrieval_model_name=None;self.open_api_config={};self.cache_bos_num=10;self.prefix_bos_num=100;self.context_idxs=[];self.max_position_embeddings=4096;self.trace=trace;self.pos=0
    def get_ppl(self,text,granularity='sentence',input_ids=None,attention_mask=None,past_key_values=None,return_kv=False,end=None,condition_mode='none',condition_pos_id=0):
        if input_ids is None:
            b=self.tokenizer(text,return_tensors='pt');input_ids=b.input_ids;attention_mask=b.attention_mask
        end=input_ids.shape[1] if end is None else min(end,input_ids.shape[1]);seq=input_ids[0,:end].tolist();t=self.trace[self.pos];self.pos+=1
        assert seq==t['input_ids'],('Replay input IDs differ',t['call'],len(seq),len(t['input_ids']))
        past=0 if past_key_values is None else past_key_values[0][0].shape[2]
        assert past==t['past_length'] and condition_mode==t['condition_mode'] and condition_pos_id==t['condition_pos_id'],('Replay scoring contract differs',t['call'])
        if past_key_values is not None:assert past_key_values[0][0].flatten().tolist()==seq[:past]
        loss=torch.tensor(t['returned_nll'],dtype=torch.float32);assert len(loss)==t['loss_tokens']
        res=loss.mean() if granularity=='sentence' else loss;marker=input_ids[:,:end].clone().reshape(1,1,end,1)
        return (res,[[marker,marker.clone()]]) if return_kv else res
trace=[json.loads(l) for l in (P/'scoring-trace.jsonl').read_text().splitlines()][2:]
c=Replay(trace);source=json.loads((P/'nq-input.json').read_text());results=[]
for ratio in [2,4]:
    f=P/f'longllmlingua-{ratio}x.json'
    if not f.exists():break
    raw=json.loads(f.read_text());before=c.pos;cfg=dict(raw['config']);cfg['context']=source['context'];result=c.compress_prompt(**cfg)
    assert result==raw['result'],('Replay result differs',ratio,result,raw['result'])
    ids=c.tokenizer.encode(result['compressed_prompt']);assert ids==raw['output_ids']
    results.append({'ratio':ratio,'exact_text_and_all_result_fields_match':True,'exact_output_ids_match':True,'scoring_calls_replayed':c.pos-before,'output_sha256':hashlib.sha256(result['compressed_prompt'].encode()).hexdigest()})
out={'method':'No model loaded. Unchanged pinned official algorithm rerun with recorded real per-token NLL and independent GGUF-derived SentencePiece tokenizer. Every scoring input ID, prefix-cache length, condition mode/position and final text/IDs verified.','cases':results,'real_inference_added':False}
(P/'recorded-nll-replay-check.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
