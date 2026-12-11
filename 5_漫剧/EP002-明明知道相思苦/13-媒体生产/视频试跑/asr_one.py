#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""输入 16k 单声道 wav，用 faster-whisper small 输出 JSON 转写（系统 python 运行）。"""
import json
import sys
import wave

import numpy as np
from faster_whisper import WhisperModel

w = wave.open(sys.argv[1], "rb")
assert w.getnchannels() == 1 and w.getframerate() == 16000
a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
w.close()
model = WhisperModel("small", device="cpu", compute_type="int8")
segs, info = model.transcribe(a, language="zh", beam_size=5)
print(json.dumps({"lang": info.language, "prob": round(info.language_probability, 3),
                  "text": "".join(s.text for s in segs).strip()}, ensure_ascii=False))
