"""出具一份卜问盘或查询盘面。使用评委另行提供的评分册判分。"""
import argparse
import json
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arena_core as bench


def chart_field(chart, field):
    if field=='all':
        return chart
    if field=='index':
        return sorted(chart)
    alias={'positions':'天体','angles':'四轴','house_cusps':'分宫','calendar':'取盘'}
    parts=field.split('/')
    parts[0]=alias.get(parts[0],parts[0])
    value=chart
    for part in parts:
        if not isinstance(value,dict) or part not in value:
            raise ValueError('本题未记载该字段，可用 index 列出盘面分区')
        value=value[part]
    return value

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('group', choices=('prospective','retrospective','archive'))
    sub=ap.add_subparsers(dest='action', required=True)
    sub.add_parser('verify')
    for cmd in ('paper','lookup','order-check'):
        parser=sub.add_parser(cmd)
        parser.add_argument('case')
        if cmd=='lookup':
            parser.add_argument('field')
    score=sub.add_parser('score')
    score.add_argument('--key', required=True, type=Path)
    score.add_argument('--answers', required=True, type=Path)
    args=ap.parse_args()
    ed=bench.Edition(HERE / args.group)
    if args.action=='verify':
        out=ed.verify()
    elif args.action=='score':
        out=bench.score(ed,bench.read(args.answers),bench.read(args.key),None,scored_methods=('western_horary',))
    elif args.action=='lookup':
        out=chart_field(ed.paper(args.case)['chart'],args.field)
    else:
        out=ed.paper(args.case)
        if args.action=='order-check':
            q=out['form']['questions'][0]
            original='在家中遗失，还是在外出期间遗失'
            changed=original in q['prompt']
            if changed:
                q['prompt']=q['prompt'].replace(original,'在外出期间遗失，还是在家中遗失')
            out={'applies':changed,'condition':'选项次序互换' if changed else '开放问答，没有选项位置','paper':out}
    print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False))
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
