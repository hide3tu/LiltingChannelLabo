"""実験用のDSpark BF16→F16 GGUF変換。公式converterではない。
対象: 5facb75c251ffd524524a544c1f5fd97ba0d6c5c / llama.cpp-omni 0b74404。
テンソル名・形状はsrc/models/dflash.cppの読み込み先へ厳密に対応させる。
トークナイザーは実験対象の本体GGUFからそのまま複写する。
"""
from pathlib import Path
import argparse,hashlib,json,struct,sys
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--engine',type=Path,required=True);p.add_argument('--target',type=Path,required=True);p.add_argument('--draft-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
sys.path.insert(0,str(a.engine/'gguf-py'))
import gguf
if a.output.exists():raise SystemExit('Output exists; refusing overwrite')
c=json.loads((a.draft_dir/'config.json').read_text());assert c['architectures']==['Qwen3DSparkModel']
s=a.draft_dir/'model.safetensors'
assert hashlib.sha256(s.read_bytes()).hexdigest()=='211eda7b962795ba727b0d7db072d8c474dc3b94075f85f123fe363caf5e9679'
with s.open('rb') as f:
 n=struct.unpack('<Q',f.read(8))[0];header=json.loads(f.read(n));offset=8+n
w=gguf.GGUFWriter(a.output,'dflash',use_temp_file=True)
r=gguf.GGUFReader(a.target)
for k,v in r.fields.items():
 if k.startswith('tokenizer.') and k!='tokenizer.ggml.mask_token_id':w.add_key_value(k,v.contents(),v.types[0],v.types[-1] if len(v.types)>1 else None)
w.add_name('MiniCPM-V-4.7-35B-A3B-DSpark-local-F16')
w.add_file_type(1)
for k,v in {'context_length':c['max_position_embeddings'],'embedding_length':c['hidden_size'],'block_count':c['num_hidden_layers'],'feed_forward_length':c['intermediate_size'],'attention.head_count':c['num_attention_heads'],'attention.head_count_kv':c['num_key_value_heads'],'attention.key_length':c['head_dim'],'attention.value_length':c['head_dim'],'rope.dimension_count':c['rope_parameters']['rope_dim'],'block_size':c['block_size']}.items():w.add_uint32('dflash.'+k,v)
w.add_float32('dflash.attention.layer_norm_rms_epsilon',c['rms_norm_eps'])
w.add_float32('dflash.rope.freq_base',c['rope_parameters']['rope_theta'])
w.add_array('dflash.target_layers',c['dflash_config']['target_layer_ids'])
w.add_uint32('tokenizer.ggml.mask_token_id',c['dflash_config']['mask_token_id'])
base={'fc.weight':'fc.weight','hidden_norm.weight':'enc.output_norm.weight','norm.weight':'output_norm.weight','markov_head.markov_w1.weight':'markov_w1.weight','markov_head.markov_w2.weight':'markov_w2.weight','confidence_head.proj.weight':'conf_proj.weight','confidence_head.proj.bias':'conf_proj.bias'}
layer={'input_layernorm':'attn_norm','post_attention_layernorm':'ffn_norm','self_attn.q_proj':'attn_q','self_attn.k_proj':'attn_k','self_attn.v_proj':'attn_v','self_attn.o_proj':'attn_output','self_attn.q_norm':'attn_q_norm','self_attn.k_norm':'attn_k_norm','mlp.gate_proj':'ffn_gate','mlp.up_proj':'ffn_up','mlp.down_proj':'ffn_down'}
manifest=[]
for name,info in header.items():
 if name=='__metadata__':continue
 assert info['dtype']=='BF16'
 if name in base:dest=base[name]
 else:
  parts=name.split('.');assert parts[0]=='layers' and parts[-1]=='weight'
  dest=f'blk.{parts[1]}.{layer[".".join(parts[2:-1])]}.weight'
 start,end=info['data_offsets']
 with s.open('rb') as f:f.seek(offset+start);raw=f.read(end-start)
 fp32=(np.frombuffer(raw,dtype='<u2').astype(np.uint32)<<16).view(np.float32).reshape(info['shape'])
 dtype=np.float32 if fp32.ndim==1 else np.float16
 arr=fp32.astype(dtype);assert np.isfinite(arr).all()
 w.add_tensor(dest,arr)
 manifest.append({'source':name,'gguf':dest,'shape':info['shape'],'dtype':str(arr.dtype),'sha256':hashlib.sha256(arr.tobytes()).hexdigest()})
w.write_header_to_file();w.write_kv_data_to_file();w.write_tensors_to_file();w.close()
check=gguf.GGUFReader(a.output)
assert len(check.tensors)==len(manifest)==62
for actual,want in zip(check.tensors,manifest):
 assert actual.name==want['gguf'] and hashlib.sha256(actual.data.tobytes()).hexdigest()==want['sha256']
report={'source_revision':'5facb75c251ffd524524a544c1f5fd97ba0d6c5c','output_sha256':hashlib.sha256(a.output.read_bytes()).hexdigest(),'output_bytes':a.output.stat().st_size,'tensors':manifest,'official_converter':False}
a.output.with_suffix('.conversion.json').write_text(json.dumps(report,indent=2))
print('Validated conversion:',report['output_bytes'],'bytes;',len(manifest),'tensors')
