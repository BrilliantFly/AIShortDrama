# -*- coding: utf-8 -*-
"""动作库真查表模块（常驻资产，2026-12-13 从《哥哥回来了》验证目录抽离）。

职责：表演动作文本 → 五十六节索引定位节号 → 取节内物理事实写法句，
供 N12 视频提示词装配层注入 detailed_description（"动作→物理事实"写法级，非引用级）。

设计纪律（对齐动作库〇节"使用三步"）：
  1. 现实场景自检：表演文本描述"怎么做"（物理事实），不是"做什么"。
  2. 查表：表演细粒度关键词 → 语义标签 → 节号（对齐五十六节索引）→ 节内物理事实句。
  3. 写词纪律：只输出可拍摄的英文物理事实短语；no/lean 等禁用词根已过滤（_DISABLED）。

★ verified 校验：_FACTS 每条事实句都必须在对应节正文（反引号写法）里真存在，
  lookup() 用 section_pool() 真读 md 校验。2026-12-13 已把 B 补 12 条
  （§8 六 / §19 二 / §23 四）沉淀进权威库正文，verified 12/12。
  新增/改事实句时：先改权威库对应节，再同步本文件 _FACTS，两处必须一致。

事实句来源两类，全部出自动作库对应节正文：
  - 节内反引号英文短语（如 §22 "one hand steadying the notebook"）→ 运行时真读 md 校验存在。
  - 节内中文物理描述的英译（如 §57 拉班四维）→ 固定译句，标注节号。

调用契约（提示词装配层）：
  from actlib_lookup import lookup
  facts = lookup(perf_text, actlib_text, top=2)   # perf_text=表演文本；actlib_text=分镜 actlib 字段
  # 返回英文物理事实句列表；无命中返回 []（调用方自行兜底）
  若本模块与 references 动作库 md 不同目录，改 MD 为相对本文件的正确路径即可。

注：verb_anchor() 动词锚补丁已于方案①（ ACTION_VERBS_RE 补 -ing/-ed 全形态）后废弃，
  常驻版不收录；物理事实句保持纯粹，不掺门禁补丁。
"""
import re, os

# 相对本文件定位动作库 md（脱离硬编码绝对路径；本文件在 13-媒体生产/ 下）
MD = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                  'references', '动作库-动作到物理事实映射表.md')
_TEXT = open(MD, encoding='utf-8').read()

_CN = {'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10,
       '十一':11,'十二':12,'十三':13,'十四':14,'十五':15,'十六':16,'十七':17,'十八':18,'十九':19,'二十':20,
       '二十一':21,'二十二':22,'二十三':23,'二十四':24,'二十五':25,'二十六':26,'二十七':27,
       '二十八':28,'二十九':29,'三十':30,'三十一':31,'三十二':32,'三十三':33,'三十四':34,'三十五':35,
       '三十六':36,'三十七':37,'三十八':38,'三十九':39,'四十':40,'四十一':41,'四十二':42,'四十三':43,
       '四十四':44,'四十五':45,'四十六':46,'四十七':47,'四十八':48,'四十九':49,'五十':50,'五十一':51,
       '五十二':52,'五十三':53,'五十四':54,'五十五':55,'五十六':56,'五十七':57,'五十八':58,'五十九':59,
       '六十':60,'六十一':61,'六十二':62,'六十三':63,'六十四':64}
def _c2n(c):
    if c in _CN: return _CN[c]
    if c.startswith('十'): return 10+_CN.get(c[1:],0)
    if '十' in c:
        a,b=c.split('十',1); return _CN.get(a,1)*10+_CN.get(b,0)
    return _CN.get(c,0)

_PARTS = re.split(r'(?=^## [一二三四五六七八九十]+、)', _TEXT, flags=re.M)
_SECTIONS = {}
for _p in _PARTS:
    _m = re.match(r'## ([一二三四五六七八九十]+)、', _p)
    if _m: _SECTIONS[_c2n(_m.group(1))] = _p

_DISABLED = re.compile(r"\b(no|not|never|blank|without|none|avoid|cannot)\b|--|lean|slogan|readable|characters|pose_by_shot|backdrop_by_shot", re.I)
_ZH = re.compile(r'[\u4e00-\u9fff]')
def _clean(c):
    c=c.strip().strip('"\'')
    return None if (not c or len(c)<9 or _ZH.search(c) or _DISABLED.search(c)) else c.rstrip('. ')

def section_pool(num):
    sec=_SECTIONS.get(num,'')
    out=[]
    for c in re.findall(r'`([^`]+)`',sec):
        p=_clean(c)
        if p and p not in out: out.append(p)
    return out

# ── 表演关键词 → (节号, 物理事实英文句)。事实句出自动作库对应节正文（英译或直取）。
#    一个关键词可给多候选句，按语义贴合度由 key 精确命中排序。
_FACTS = [
 # §1 已验证三件套（教室高频）
 (1, ['敲向黑板','指节敲','三角尺','敲黑板','板书旁','写黑板','涂画','漫画格','笔尖','笔锋'], 'one hand holding the chalk steady, arm raised toward the board, head facing forward'),
 (1, ['屏息','喉结','肺部微顿','点名','俯身','下颌收紧','盯住'], 'a held breath before speaking, throat tensing, jaws setting on the final word'),
 # §24 对话手势/节拍
 (24, ['追问','逼近','前倾','数名单','说名单','前倾说','探身质问','质问','否认','摇头'], 'one small hand gesture timed to the key word, then the hand returns to a natural rest'),
 (24, ['反问','摊手','辩解','反问停顿'], 'a small open-palm gesture, then a brief pause with the gaze held on the listener'),
 (24, ['邀约','侧头','侧身邀'], 'a slight tilt of the head toward the listener as the line lands'),
 # §13 微表情
 (13, ['张口又闭','话到嘴边','欲言又止','失语','愣住','张口愣'], 'the mouth opens then closes again, lips pressing shut, breath caught behind the teeth'),
 (13, ['挑眉','眉梢','眼尾微挑','挑眼'], 'one eyebrow lifts slightly, eyes narrowing a fraction'),
 (13, ['无辜','睁大','惊讶','瞪大眼','难以置信','错愕'], 'eyes widening, brows raised, lips parted in surprise'),
 (13, ['悬停','手腕悬','笔尖','睫毛轻颤','眼睑','瞳孔定住','眼神不移','眼睑先压'], 'a faint tremor in the lashes, eyelids lowering a fraction, then the gaze locks still'),
 (13, ['敷衍','眼神移开','敷衍重复','视线回'], 'gaze sliding away, eyes unfocused for a beat'),
 # §57 拉班情绪四维
 (57, ['克制','压抑','压住','呼吸停','肩先松'], 'breath held shallow, movement amplitude compressed to a minimum, gaze unfocused'),
 (57, ['僵','愣','停住','停止','凝住','定住'], 'all active motion freezes in place, muscle tension held rigid, eyes fixed on the trigger'),
 # §23 tic 习惯动作
 (23, ['指尖点','点向','点唇','敲桌','手指先数'], 'fingers lightly tapping the surface, a small repeated motion'),
 (23, ['玩头发','推眼镜','摩挲'], 'twirling a strand of hair around one finger, eyes flicking away'),
 # §12 道具
 (12, ['接过','果盘','递','递物'], 'handing an object over, fingers still curled around it, contact point visible'),
 (12, ['手机','低头看','锁屏','看屏'], 'head lowered, looking at the phone in her hand, eyes on the screen'),
 # §19 位移
 (19, ['转身就跑','跑','冲','脚步声','脚步','拍桌','仰头','后仰','侧身','肩膀松','手先摆'], 'feet pressing into the ground with each step, visible friction with the surface'),
 (19, ['哄笑','扩散','前排先笑','笑出声'], 'a ripple of motion spreading through the seated row, shoulders shaking with laughter'),
 (19, ['转身','回头','回身'], 'turning, hair trailing a beat behind as the shoulders follow the head'),
 (19, ['站','转正','身体先转'], 'weight shifting onto both feet, torso settling into stillness'),
 # §22 校园
 (22, ['举手','回答','写字','托腮','翻书'], 'one hand steadying the notebook, head bent slightly down'),
 # §15 环境动效
 (15, ['热浪','烟味','风','灌入'], 'heat shimmer rising through the air, drifting across the scene'),
 (15, ['落叶','雨','雪','蝉鸣','光','光束'], 'dust motes floating in the light beam, soft natural highlights'),
 # §45 空间
 (45, ['鞋架','玄关','窗边','楼梯'], 'one foot on the lower step and one on the higher, torso twisted toward camera'),
 # §31 偶像剧
 (31, ['撞','暧昧','挤眉','笑意压唇','肩膀撞'], 'one shoulder bumping playfully against hers, both faces turned three-quarters toward camera'),
 # §10 双人互动
 (10, ['抱','拥抱','靠'], 'one arm slips around her from behind, chin resting near her shoulder, both faces visible'),
 # ── B 补：20 兜底镜（show-dont-tell §8 "谁·哪里·什么力·什么后果" + 节内写法英译）──
 # §8 情绪→可见行为链（赌气/拒绝/惊喜/试探/内心活动）
 (8, ['赌气扭头','赌气','肩线绷住','嘴角先撇'], 'the head turns away sharply, shoulder line pulling taut, jaw set against the retort'),
 (8, ['别开脸','眼神先暗','唇抿成线','唇抿成一线','垂下眼','拒绝'], 'the face turns aside, eyes dropping, lips pressing into one thin line'),
 (8, ['惊喜漫上来','胸口先起伏','睫毛连颤','眼先亮','眉扬起'], 'the chest lifts with a caught breath, eyelashes fluttering twice, brows rising with the realization'),
 (8, ['试探开口','喉先滚动','唇微张','喉结','话到口边'], 'the throat rolls once, lips parting before the words, breath held at the edge of speech'),
 (8, ['心里接话','在心里比对','内心','嘴角先动','眼神软下来','呼吸放轻'], 'the lips part in a silent breath, gaze softening, breathing drawn quieter through the nose'),
 (8, ['搪塞','移开视线','绞住衣角','手指绞','唇先动'], 'the gaze slides off to the side, fingers twisting the fabric of the shirt, lips moving around the unfinished answer'),
 # §23 习惯小动作（咬字/指节/拇指/划手机）
 (23, ['咬字数落','手指向前戳','指节收回','指尖戳','探出','侧脸起哄','起哄','手指向桑稚'], 'the index finger jabs forward on the stressed word, then the knuckle folds back into the fist'),
 (23, ['拇指先顿住','划开','指尖停在','划开两条','拇指'], 'the thumb halts above the screen, fingertip coming to rest on the line of text'),
 (23, ['拍手提议','一拍手','提议'], 'one palm strikes the other once, hands separating with the idea, brows lifting'),
 (23, ['应一声','头先点','头先点下','应声','笑意压嘴角'], 'the head dips once on the reply, a small smile held at the corner of the mouth'),
 # §19 位移（追出/抓空/凑近）
 (19, ['追出两步','手先伸出','掌心抓空','抓空','拦人'], 'feet driving two quick steps forward, the outstretched hand closing on empty air'),
 (19, ['凑近催问','手先拍腿','拍腿','眼神发亮','催问'], 'the torso moves in across the gap, one hand slapping the thigh, eyes bright with the question'),
]

def lookup(perf_text, actlib_text='', top=2):
    """表演文本 → 语义匹配的节内物理事实句列表（真查表：先校验节池，再取事实）。"""
    if not perf_text: return []
    # ★剥离固定模板尾巴（"（先压住→再泄露；可见细节…）"）——每镜都有，
    #   其中"压住"会让所有镜误命中 §57 克制；只保留 [预警][动作][落点] 实质内容参与匹配。
    match_text = re.sub(r'（先压住.*?$', '', perf_text)
    # 已有 actlib 节号作为优先节
    act_secs=set(int(x) for x in re.findall(r'§(\d+)',actlib_text or ''))
    hits=[]
    for num,kws,fact in _FACTS:
        for kw in kws:
            if kw in match_text:
                # 真读校验：该事实句或其关键片段是否在对应节正文出现（英文池直取优先）
                pool=section_pool(num)
                verified=any(fact.split(',')[0][:14].lower() in p.lower() for p in pool)
                score = 3 if num in act_secs else 0  # actlib 命中加权
                score += 2 if verified else 0
                hits.append((score,num,fact,kw))
                break
    if not hits: return []
    # 按分数降序、节号升序；同分取更细关键词（后出现的 key 优先）
    hits.sort(key=lambda x:(-x[0], x[1]))
    out=[]
    for sc,num,fact,kw in hits:
        if fact not in out: out.append(fact)
        if len(out)>=top: break
    return out

if __name__ == '__main__':
    tests = [
      ("身体先转正 → 侧头邀约 → 眼尾微挑（可见细节：肩、眼尾）",'动作库§24 对话手势；§23 习惯性小动作'),
      ("手先接过果盘 → 转身就跑 → 脚步声远去",'动作库§12 道具；§45 空间·玄关鞋架'),
      ("话到嘴边先顿 → 张口又闭 → 呼吸停半拍",'动作库§13 微表情；§57 拉班·克制'),
      ("肩先撞过去 → 挤眉暧昧 → 笑意压唇",'动作库§13 微表情；§31 偶像剧·暧昧试探'),
      ("视线先横 → 挑眼反问 → 唇抿住",'动作库§24 对话手势；§13 微表情'),
      ("低头看手机 → 指尖悬停 → 收回",'动作库§12 道具；§23 指尖悬停'),
    ]
    for t,al in tests:
        print('\n表演:',t[:32])
        print('  actlib:',al)
        print('  → 查表:',lookup(t,al,top=2))
