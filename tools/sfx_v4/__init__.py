"""효과음 v4 합성 묶음 (S4, 2026-11-29). 외부 음원·AI 생성 없이 코드로만 만든다.

dsp: 합성·필터·잔향 도구, kit: 공통 재료와 등록표, combat/body/boss: 소리 설계(계열별).
불러오면 모든 소리가 kit.SOUNDS에 등록된다.
"""
from . import body, boss, combat  # noqa: F401  (등록)
from .kit import SOUNDS  # noqa: F401
