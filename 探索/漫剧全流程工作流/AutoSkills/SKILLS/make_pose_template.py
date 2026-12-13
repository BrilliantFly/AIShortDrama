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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--w", type=int, default=768)
    ap.add_argument("--h", type=int, default=1344)
    ap.add_argument("--rows", type=int, default=4)
    ap.add_argument("--cols", default="5,5,5,5")
    args = ap.parse_args()
    cols = tuple(int(x) for x in args.cols.split(","))
    img = make_classroom(args.w, args.h, args.rows, cols)
    img.save(args.out)
    print("pose 底图 ->", args.out, img.size)


if __name__ == "__main__":
    main()
