# -*- coding: utf-8 -*-
"""pytest 경로 설정: code/ 를 import 경로에 추가(v2 패키지 import용)."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODE = os.path.join(ROOT, "code")
if CODE not in sys.path:
    sys.path.insert(0, CODE)
