#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""跨层台词覆盖门禁：剧本台词集 ⊆ 分镜台词集（逐字/片段）+ OS 归属对账。

背景（经验库 F176/F177/F179）：
  storyboard_lint / screenplay_index 只校验"写出来的台词合规"，
  不校验"剧本台词是否都写出"——原版分镜自身漏掉 6 处剧本已有台词 +
  4 条叙述者 OS，门禁照样 PASS。这是机械门的语义盲区，本门禁补此缺口。

判据分层（避免误杀合理精简）：
  【FAIL·硬】OS 覆盖：剧本每条 [OS] 台词必须能在分镜 OS 池找到（整句或分句片段）。
  【FAIL·硬】OS 归属：匹配上的 OS，剧本角色须与分镜角色一致。
  【WARN·软】对白覆盖：剧本有声对白须在分镜对白池找到（整句或前 12 字片段）。
             合理精简/拆镜改写会命中 WARN，不阻断；--strict 升为 FAIL。
  画面文字 / 画外音 / 群演插话：只统计，不计 FAIL/WARN（分镜常改写为描述）。

用法：
  python check_storyboard_coverage.py 剧本.md 分镜.md
  python check_storyboard_coverage.py 剧本.md 分镜.md --strict   # 对白缺失也阻断
  python check_storyboard_coverage.py 剧本.md 分镜.md --json out.json
"""
from __future__ import annotations
import argparse
import json
import re
import sys

# 规范化：去标点/空白，只留中文/英文/数字（拆镜子镜拼回 = 原句）
PUNC = re.compile(
    r'[\s\uFF0C\u3002\uFF01\uFF1F\u3001\uFF1B\uFF1A"\u201C\u201D\u2018\u2019'
    r'\uFF08\uFF09\u300A\u300B\u3008\u3009\u2014\u2026\u00B7\u300C\u300D'
    r'\[\]\-~,.;:!?"\'()\u3010\u3011\uff5c/]+'
)

def norm(s: str) -> str:
    return PUNC.sub('', s)

def classify(speaker: str, is_os: bool) -> str:
    if is_os:
        return 'OS'
    if '画面文字' in speaker or '画内文字' in speaker or speaker.startswith('['):
        return '画面文字'
    if '画外' in speaker:
        return '画外音'
    if re.search(r'\uFF08\u63D2\u8BDD|\uFF08\u7FA4|\uFF08\u5B66\u751F', speaker):
        return '群演插话'
    return '对白'

# 剧本非台词行前缀（声音设计/节奏表/镜头描述等）
SKIP_SPEAKERS = {'声音', '终点', '表演', '纪律', '对位', '焦点', '运镜意图', '落点', '镜头功能'}

def extract_script(path: str) -> list[dict]:
    out = []
    with open(path, encoding='utf-8') as fh:
        for ln in fh:
            ln = ln.strip()
            if not ln or ln.startswith(('#', '|', '>', '-')):
                continue
            m = re.match(r'^(\[OS\]\s*)?([^\uFF1A:]{1,14})[\uFF1A:](.+)$', ln)
            if not m:
                continue
            is_os = bool(m.group(1))
            who = m.group(2).strip()
            text = re.sub(r'\uFF08[^\uFF09]*\uFF09', '', m.group(3)).strip()
            if not text or who in SKIP_SPEAKERS:
                continue
            out.append(dict(who=who, text=text, os=is_os, kind=classify(who, is_os)))
    return out

def extract_storyboard(path: str) -> list[dict]:
    out = []
    with open(path, encoding='utf-8') as fh:
        for ln in fh:
            ln = ln.strip()
            if not ln.startswith('- \u5BF9\u767D'):  # '- 对白'
                continue
            body = ln.split('\uFF1A', 1)[1].strip() if '\uFF1A' in ln else ''
            if not body or body in ('\u65E0', '\u65E0\u3002'):
                continue
            # 有声对白 「...」
            for q in re.findall(r'\u300C([^\u300D]+)\u300D', body):  # 「」
                out.append(dict(who='', text=q, os=False, kind='对白'))
            # OS [OS] 角色：...（——后缀）
            for who, text in re.findall(
                    r'\[OS\]\s*([^\uFF1A:]{1,12})[\uFF1A:](.+?)(?:\u2014\u2014|$)', body):
                out.append(dict(who=who.strip(), text=text.strip().rstrip('\u3002'),
                                os=True, kind='OS'))
            # 画内文字（画面文字）
            for text in re.findall(r'\u753B\u5185\u6587\u5B57[\uFF1A:](.+?)(?:\u2014\u2014|$)', body):
                out.append(dict(who='', text=text, os=False, kind='画面文字'))
            # 画外音
            for who, text in re.findall(
                    r'([^\uFF08\u3010\[\]]{1,8})\u753B\u5916[\uFF1A:](.+?)(?:\u2014\u2014|$)', body):
                out.append(dict(who=who.strip(), text=text.strip().rstrip('\u3002'),
                                os=False, kind='画外音'))
    return out

def segments(text: str) -> list[str]:
    """返回整句 + 按句号/问号/感叹号切出的分句（用于长 OS 片段匹配）。"""
    nt = norm(text)
    if not nt:
        return []
    parts = [norm(p) for p in re.split(r'[\u3002\uFF01\uFF1F]', text) if len(norm(p)) >= 6]
    return [nt] + parts

def covered(text: str, pool: str) -> bool:
    """覆盖判定：整句 / 前 12 字 / 任一分句前 12 字命中。"""
    nt = norm(text)
    if len(nt) < 2:
        return True
    if nt in pool:
        return True
    if len(nt) >= 12 and nt[:12] in pool:
        return True
    for seg in segments(text)[1:]:
        if len(seg) >= 8 and seg[:12] in pool:
            return True
    return False

def check(script_path: str, storyboard_path: str, strict: bool = False) -> dict:
    sc = extract_script(script_path)
    sb = extract_storyboard(storyboard_path)
    pools = {}
    for k in ('对白', 'OS', '画面文字', '画外音', '群演插话'):
        pools[k] = norm(''.join(x['text'] for x in sb if x['kind'] == k))
    pools['ALL'] = norm(''.join(x['text'] for x in sb))

    os_missing, os_mismatch = [], []
    sb_os = [(norm(x['text']), x['who']) for x in sb if x['os']]
    for item in sc:
        if item['kind'] != 'OS':
            continue
        nt = norm(item['text'])
        hit = None
        for st, sw in sb_os:
            if not st or not nt:
                continue
            # 短句（<8 字）用精确相等；长句用任一侧前 12 字重合（分镜常改写后半句）
            short_hit = len(nt) < 8 and nt == st
            long_hit = (len(nt) >= 8 and len(st) >= 8 and
                        (nt[:12] in st or st[:12] in nt or
                         any(len(g) >= 8 and g[:12] in st for g in segments(item['text'])[1:])))
            if short_hit or long_hit:
                hit = sw
                break
        if hit is None:
            os_missing.append(dict(who=item['who'], text=item['text']))
        elif norm(hit) != norm(item['who']):
            os_mismatch.append(dict(script=item['who'], storyboard=hit, text=item['text']))

    dlg_missing = []
    for item in sc:
        if item['kind'] != '对白':
            continue
        if not covered(item['text'], pools['对白']):
            dlg_missing.append(dict(who=item['who'], text=item['text']))

    stat = dict(
        script_lines=len(sc), storyboard_lines=len(sb),
        os_total=sum(1 for x in sc if x['kind'] == 'OS'),
        dialogue_total=sum(1 for x in sc if x['kind'] == '对白'),
        visual_total=sum(1 for x in sc if x['kind'] == '画面文字'),
        offscreen_total=sum(1 for x in sc if x['kind'] == '画外音'),
        extra_total=sum(1 for x in sc if x['kind'] == '群演插话'),
        os_missing=os_missing, os_mismatch=os_mismatch, dialogue_missing=dlg_missing,
    )
    hard_fail = len(os_missing) + len(os_mismatch)
    soft = len(dlg_missing)
    stat['hard_fail'] = hard_fail
    stat['soft_warn'] = soft
    stat['pass'] = hard_fail == 0 and (not strict or soft == 0)
    return stat

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='跨层台词覆盖门禁（剧本 ⊆ 分镜 + OS 归属对账）')
    ap.add_argument('script', help='剧本.md')
    ap.add_argument('storyboard', help='分镜.md')
    ap.add_argument('--strict', action='store_true', help='对白缺失也判 FAIL（默认 WARN）')
    ap.add_argument('--json', help='结果写 JSON 文件')
    args = ap.parse_args(argv)

    for p in (args.script, args.storyboard):
        try:
            open(p, encoding='utf-8').read(1)
        except OSError as e:
            print('FAIL: 文件不可读:', p, e)
            return 2

    st = check(args.script, args.storyboard, args.strict)
    print('=' * 68)
    print('跨层台词覆盖门禁  剧本 %d 条 / 分镜 %d 条' %
          (st['script_lines'], st['storyboard_lines']))
    print('=' * 68)
    print('  剧本台词分布: 对白 %d / OS %d / 画面文字 %d / 画外音 %d / 群演 %d' %
          (st['dialogue_total'], st['os_total'], st['visual_total'],
           st['offscreen_total'], st['extra_total']))
    print('  【硬】OS 缺失 %d 条 / OS 归属错配 %d 条' %
          (len(st['os_missing']), len(st['os_mismatch'])))
    for x in st['os_missing']:
        print('     缺失 [%s] %s' % (x['who'], x['text'][:52]))
    for x in st['os_mismatch']:
        print('     错配 剧本[%s] vs 分镜[%s]: %s' %
              (x['script'], x['storyboard'], x['text'][:40]))
    tag = 'FAIL' if args.strict else 'WARN'
    print('  【软·%s】对白缺失 %d 条（合理精简/拆镜改写会命中，不阻断；--strict 升 FAIL）' %
          (tag, len(st['dialogue_missing'])))
    for x in st['dialogue_missing'][:20]:
        print('     缺 [%s] %s' % (x['who'], x['text'][:46]))

    if args.json:
        with open(args.json, 'w', encoding='utf-8') as fh:
            json.dump(st, fh, ensure_ascii=False, indent=2)
        print('  JSON:', args.json)

    verdict = 'PASS' if st['pass'] else 'FAIL'
    print('-' * 68)
    print('%s  硬失败 %d / 软提醒 %d%s' %
          (verdict, st['hard_fail'], st['soft_warn'], '（strict 模式）' if args.strict else ''))
    return 0 if st['pass'] else 1

if __name__ == '__main__':
    sys.exit(main())
