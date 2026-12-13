# -*- coding: utf-8 -*-
"""教室通用 Pose 底图生成器（F138 落地件：几何投影转交给人）。

生成 OpenPose 风格骨架图（黑底彩色骨架），用于 Z-Image-Turbo-Fun-Controlnet-Union
的 pose 控制输入，锁死多人群像的朝向/站位/布局，消灭"抽卡式朝向返工"。

教室范式（后排机位，视线朝向讲台）：
  - 顶部 12% 留空（讲台区：不给骨架，配合提示词"讲台完全空"）
  - 4 排坐姿学生（后排机位：前排远小在上、后排近大在下），骨架为背面坐姿
  - 单人单桌：横向间距均匀，无并排

用法：
  python make_pose_template.py --out <输出.png> --w 768 --h 1344 \
      [--rows 4] [--cols "5,5,5,5"] [--title 教室后排机位]

骨架绘制用标准 OpenPose 18 点配色（controlnet pose 模式认这个格式）。
"""
import argparse

# 标准 OpenPose 18 点 limb 配色（r,g,b）
POSE_COLORS = [
    (255, 0, 0), (255, 85, 0), (255, 170, 0), (255, 255, 0), (170, 255, 0),
    (85, 255, 0), (0, 255, 0), (0, 255, 85), (0, 255, 170), (0, 255, 255),
    (0, 170, 255), (0, 85, 255), (0, 0, 255), (85, 0, 255), (170, 0, 255),
    (255, 0, 255), (255, 0, 170), (255, 0, 85),
]


def draw_seated_back(canvas, cx, cy, s, lw):
    """背面坐姿骨架：头圈+颈+肩线+脊柱到坐骨+双臂垂放。(cx,cy)=头心, s=头半径。"""
    from PIL import ImageDraw
    d = ImageDraw.Draw(canvas)
    head, neck, sh = POSE_COLORS[0], POSE_COLORS[1], POSE_COLORS[2]
    torso, arm_l, arm_r = POSE_COLORS[3], POSE_COLORS[6], POSE_COLORS[9]
    hip = POSE_COLORS[12]
    r = s
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=head)                       # 头
    d.line([cx, cy + r, cx, cy + r + r], fill=neck, width=lw)                    # 颈
    sh_y = cy + r * 2
    d.line([cx - r * 1.7, sh_y, cx + r * 1.7, sh_y], fill=sh, width=lw)          # 肩线
    hip_y = sh_y + r * 3.2
    d.line([cx, sh_y, cx, hip_y], fill=torso, width=lw)                          # 脊柱
    d.line([cx - r * 1.2, hip_y, cx + r * 1.2, hip_y], fill=hip, width=lw)       # 坐骨/髋
    d.line([cx - r * 1.7, sh_y, cx - r * 2.1, sh_y + r * 2.0], fill=arm_l, width=lw)  # 左臂垂放
    d.line([cx + r * 1.7, sh_y, cx + r * 2.1, sh_y + r * 2.0], fill=arm_r, width=lw)  # 右臂垂放


def make_classroom(w=768, h=1344, rows=4, cols=(5, 5, 5, 5), lw=10):
    """教室后排机位骨架图：讲台区留空 + rows 排坐姿学生（前排小在上）。"""
    from PIL import Image
    img = Image.new("RGB", (w, h), (0, 0, 0))
    podium_h = int(h * 0.12)                       # 讲台区留空（配"讲台完全空"提示词）
    top = podium_h + int(h * 0.05)                 # 第一排（最远）起始 y
    bottom = int(h * 0.94)                         # 最后一排（最近）底部
    n = rows
    for i in range(n):
        t = i / max(n - 1, 1)                      # 0=最远排, 1=最近排
        y = int(top + (bottom - top - int(h * 0.16)) * t)
        s = int(14 + 22 * t)                       # 头半径：远小近大
        k = cols[i] if i < len(cols) else 5
        margin = int(w * 0.10)
        step = (w - 2 * margin) / max(k - 1, 1) if k > 1 else 0
        lw_i = max(6, int(lw * (0.6 + 0.4 * t)))
        for j in range(k):
            cx = int(margin + step * j) if k > 1 else w // 2
            draw_seated_back(img, cx, y, s, lw_i)
    return img


def draw_seated_profile(canvas, cx, cy, s, lw, head_turn=0.0):
    """侧面坐姿骨架（面向画面左侧=教室前方）：头+颈+躯干+水平大腿+垂下小腿+垂臂。
    head_turn>0 时头部向右后方偏转（回头看右侧同伴），cx,cy=头心，s=头半径。"""
    from PIL import ImageDraw
    d = ImageDraw.Draw(canvas)
    head, neck, sh = POSE_COLORS[0], POSE_COLORS[1], POSE_COLORS[2]
    torso, arm_l, arm_r = POSE_COLORS[3], POSE_COLORS[6], POSE_COLORS[9]
    hip, knee = POSE_COLORS[12], POSE_COLORS[13]
    r = s
    hx = cx + int(r * 1.6 * head_turn)            # 头转：向右后方偏移
    hy = cy + int(r * 0.5 * head_turn)
    d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=head)
    sx, sy = cx + int(r * 0.9), cy + r * 2        # 肩点（侧面窄）
    d.line([hx, hy + r, sx, sy], fill=neck, width=lw)
    d.line([sx - r * 0.8, sy, sx + r * 1.4, sy], fill=sh, width=lw)
    hip_x, hip_y = cx + r * 1.1, sy + r * 3.0
    d.line([sx + int(r * 0.3), sy, hip_x, hip_y], fill=torso, width=lw)
    kx, ky = cx - r * 2.6, hip_y                  # 大腿水平向前（画面左）
    d.line([hip_x, hip_y, kx, ky], fill=hip, width=lw)
    fy = ky + r * 2.8                             # 小腿垂下
    d.line([kx, ky, kx, fy], fill=knee, width=lw)
    d.line([kx - r * 0.9, fy, kx + r * 0.4, fy], fill=knee, width=lw)   # 脚
    d.line([sx, sy + r * 0.4, sx - r * 1.2, sy + r * 1.8], fill=arm_l, width=lw)  # 臂前伸搭桌
    d.line([sx + r * 0.5, sy + r * 0.4, sx - r * 0.6, sy + r * 1.8], fill=arm_r, width=lw)


def make_side_duo(w=768, h=1344, lw=10):
    """侧面双人中景骨架（S005 范式）：两女生同向坐（面向画面左=教室前方），
    左为同桌（头转回看右侧同伴），右为女主（面向前方）。单人单桌间距，全身露脚。"""
    from PIL import Image
    img = Image.new("RGB", (w, h), (0, 0, 0))
    s = 42                                        # 头半径（中景两人半身偏大）
    cy = int(h * 0.46)                            # 头心高度
    x_deskmate = int(w * 0.40)                    # 左：同桌（靠教室前方）
    x_girl = int(w * 0.68)                        # 右：女主
    draw_seated_profile(img, x_girl, cy, s, lw, head_turn=0.0)      # 女主面向前方
    # F144: head_turn 0.9→0.4 —— 0.9 时头心右移约60px+下移19px，模型把"大幅回头"
    # 诠释成起身/挪凳子凑过去（S005 实测）。微侧头幅度配合 pose_tail 护栏句才稳。
    draw_seated_profile(img, x_deskmate, cy, s, lw, head_turn=0.4)  # 同桌微侧头看同伴
    return img


def draw_seated_back(canvas, cx, cy, s, lw, head_turn=0.0, nudge=None):
    """背面坐姿骨架（F145 机位方案配套）：对称双肩+后脑勺+对称垂臂+坐姿腿。
    head_turn>0 时头圈向右偏移（F147：背影语境下侧头必须画进骨架——纯提示词
    侧头执行不稳定，骨架明确偏头后模型不再放大成转身）。
    nudge='right' 时右臂侧伸、肘部捅向右侧同伴（F148：上课提醒不转头，用胳膊肘捅）。"""
    from PIL import ImageDraw
    d = ImageDraw.Draw(canvas)
    head, neck, sh = POSE_COLORS[0], POSE_COLORS[1], POSE_COLORS[2]
    torso, arm_l, arm_r = POSE_COLORS[3], POSE_COLORS[6], POSE_COLORS[9]
    hip, knee = POSE_COLORS[12], POSE_COLORS[13]
    r = s
    hx = cx + int(r * 0.6 * head_turn)                              # F147: 头圈侧偏
    d.ellipse([hx - r, cy - r, hx + r, cy + r], fill=head)          # 后脑勺
    sx, sy = cx, cy + r * 2
    d.line([hx, cy + r, sx, sy], fill=neck, width=lw)
    d.line([sx - r * 1.3, sy, sx + r * 1.3, sy], fill=sh, width=lw)  # 对称宽肩
    hip_y = sy + r * 3.0
    d.line([sx, sy, sx, hip_y], fill=torso, width=lw)
    d.line([sx - r * 1.3, sy + r * 0.3, sx - r * 0.7, hip_y - r * 0.2], fill=arm_l, width=lw)
    if nudge == "right":
        # F148 捅肘臂：肩→肘水平外伸，肘→前臂斜向下捅向同伴手臂区
        ex, ey = sx + r * 2.6, sy + r * 0.4                       # 肘尖
        d.line([sx + r * 1.3, sy + r * 0.3, ex, ey], fill=arm_r, width=lw)   # 上臂外伸
        d.line([ex, ey, ex - r * 0.9, ey + r * 1.5], fill=arm_r, width=lw)   # 前臂下捅
        d.ellipse([ex - r * 0.35, ey - r * 0.35, ex + r * 0.35, ey + r * 0.35],
                  fill=arm_r)                                     # 肘点强化
    else:
        d.line([sx + r * 1.3, sy + r * 0.3, sx + r * 0.7, hip_y - r * 0.2], fill=arm_r, width=lw)
    d.line([sx - r * 0.9, hip_y, sx + r * 0.9, hip_y], fill=hip, width=lw)
    ky = hip_y + r * 2.6
    d.line([sx - r * 0.6, hip_y, sx - r * 0.6, ky], fill=knee, width=lw)
    d.line([sx + r * 0.6, hip_y, sx + r * 0.6, ky], fill=knee, width=lw)
    d.line([sx - r * 1.0, ky, sx - r * 0.2, ky], fill=knee, width=lw)
    d.line([sx + r * 0.2, ky, sx + r * 1.0, ky], fill=knee, width=lw)


def make_back_duo(w=768, h=1344, lw=10, nudge=False):
    """背面双人坐姿骨架（F145：S005/S012/S013 过肩背影机位专用）。
    两女生并排各坐各桌（相邻单桌间距），均背面朝教室前方。
    nudge=True（F148）：头全部朝前，左者（同桌）右臂侧伸捅肘——上课提醒的
    真实课堂动作，替代侧头（上课转头违和，用户 12-13 订正）。"""
    from PIL import Image
    img = Image.new("RGB", (w, h), (0, 0, 0))
    s = 40
    cy = int(h * 0.44)
    draw_seated_back(img, int(w * 0.34), cy, s, lw,
                     nudge="right" if nudge else None)            # 左：同桌（捅肘）
    draw_seated_back(img, int(w * 0.66), cy, s, lw)               # 右：女主
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--w", type=int, default=768)
    ap.add_argument("--h", type=int, default=1344)
    ap.add_argument("--rows", type=int, default=4)
    ap.add_argument("--cols", default="5,5,5,5")
    ap.add_argument("--mode", default="classroom",
                    choices=["classroom", "side-duo", "back-duo", "back-duo-nudge"],
                    help="classroom=后排机位成排背面坐姿；side-duo=侧面双人同向坐+一人回头；back-duo=背面双人并排坐；back-duo-nudge=背面双人+捅肘提醒（F148）")
    args = ap.parse_args()
    if args.mode == "side-duo":
        img = make_side_duo(args.w, args.h)
    elif args.mode == "back-duo":
        img = make_back_duo(args.w, args.h)
    elif args.mode == "back-duo-nudge":
        img = make_back_duo(args.w, args.h, nudge=True)
    else:
        cols = tuple(int(x) for x in args.cols.split(","))
        img = make_classroom(args.w, args.h, args.rows, cols)
    img.save(args.out)
    print("pose 底图 ->", args.out, img.size)


if __name__ == "__main__":
    main()
