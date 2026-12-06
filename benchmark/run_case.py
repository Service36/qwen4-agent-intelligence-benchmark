"""Run one isolated synthetic fixture against a compatible Strata API."""
from __future__ import annotations
import argparse, hashlib, json, pathlib
from .agent_loop import run_agent_case
from .api_client import StrataClient
from .tokenizer_utils import QwenTokenizer
from .scoring import score_result

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--fixture',required=True,type=pathlib.Path)
    p.add_argument('--kv',choices=('q4_0','int8'),required=True)
    p.add_argument('--effort',choices=('low','high'),default='low')
    p.add_argument('--seed',type=int,choices=(42,123),default=42)
    p.add_argument('--profile-max-context',type=int)
    p.add_argument('--output',required=True,type=pathlib.Path)
    p.add_argument('--profile-manifest-sha256',default='')
    args=p.parse_args()
    fixture=json.loads(args.fixture.read_text(encoding='utf-8'))
    tokenizer=QwenTokenizer.load()
    result=run_agent_case(kv=args.kv,effort=args.effort,seed=args.seed,
      scenario_id=fixture['scenario_id'],context_target=fixture['context_target_tokens'],
      user_prompt=fixture['user_message'],fixture_sha256=fixture['fixture_sha256'],
      profile_manifest_sha256=args.profile_manifest_sha256,api=StrataClient(),tokenizer=tokenizer,
      checkpoint_path=None,profile_max_context=args.profile_max_context)
    result["score_breakdown"]=score_result(result)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'run_id':result['run_id'],'classification':result['classification'],
      'raw_score':result.get('score_breakdown',{}).get('raw_score'),'output_file':str(args.output)},ensure_ascii=False))
if __name__=='__main__': main()
