# -*- coding: utf-8 -*-
"""单段对白 ASR 转写（固化自 EP002 asr_one，原样通用）。

输入 16k 单声道 wav，用 faster-whisper small 输出 JSON 转写（系统 python 运行）。
用途：H3 单段门对白验证——段成片抽音轨→转写→与剧本台词对账。

用法（系统 python，需 faster-whisper）：
  ffmpeg -i <段.mp4> -ar 16000 -ac 1 <段>.wav
  python asr_one.py <段>.wav
输出：{"lang": "zh", "prob": 0.98, "text": "..."}
"""
import json
import sys
import wave

import numpy as np
from faster_whisper import WhisperModel

w = wave.open(sys.argv[1], "rb")
assert w.getnchannels() == 1 and w.getframerate() == 16000, "需 16k 单声道 wav"
a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
w.close()
model = WhisperModel("small", device="cpu", compute_type="int8")
segs, info = model.transcribe(a, language="zh", beam_size=5)
print(json.dumps({"lang": info.language, "prob": round(info.language_probability, 3),
                  "text": "".join(s.text for s in segs).strip()}, ensure_ascii=False))
