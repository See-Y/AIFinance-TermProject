#!/usr/bin/env bash
# 전체 테스트 실행. (로컬 PC에서는 그냥 `pytest`만 해도 됩니다.)
set -e
python3 -m pytest "$@"
