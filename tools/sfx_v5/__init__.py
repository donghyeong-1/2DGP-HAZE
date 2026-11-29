"""효과음 v5 합성 묶음 (W-F, 2026-11-29). 참고 게임의 소리 문법(docs/sfx_reference.md)을 따라 코드로만 새로 만든다.

kit: 공통 재료·등록표(합성 도구 dsp는 v4 것), weapons: 무기·차징·궁극기, creatures: 재질·몸·적·보상,
flow: v4 설계를 그대로 물려받는 소리, k2: K2(11/29) 새 동작의 소리. 불러오면 모든 소리가 kit.SOUNDS에 등록된다.
"""
from . import creatures, flow, weapons, k2  # noqa: F401  (등록. k2 = K2 새 동작, weapons 뒤)
from .kit import SOUNDS  # noqa: F401
