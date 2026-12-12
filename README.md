<div align="center">

# 트윈 캐러밴 · AI

**코디 분석 · 상인 소개 · 맞춤 멘트**

<p>
<a href="https://twin-caravan.github.io/.github/"><img src="https://raw.githubusercontent.com/twin-caravan/.github/main/profile/images/chip-video.png" alt="시연영상 보기" width="139"></a> &nbsp; <a href="https://github.com/twin-caravan/backend#새-클론에서-시작하기"><img src="https://raw.githubusercontent.com/twin-caravan/.github/main/profile/images/chip-quickstart.png" alt="로컬에서 실행하기" width="154"></a>
</p>

</div>


공개를 선택한 코디에서 색감과 장식 특징을 읽어요. 판매자에게는 물건의 소개 초안을, 구매자에게는 고른 물건을 자신의 코디에 더하는 방법을 루미의 말로 제안해요.

## 실행하기

웹앱과 함께 시작하려면 [백엔드 빠른 시작](https://github.com/twin-caravan/backend#새-클론에서-시작하기)을 사용해요. 스크립트가 백엔드와 AI 서버를 함께 실행해요.

| 모드 | 설정 |
| --- | --- |
| 템플릿 | `AI_PROVIDER=template` |
| Gemini | `AI_PROVIDER=gemini`과 `GEMINI_API_KEY` |
| Ollama | `AI_PROVIDER=ollama`와 로컬 Ollama 서비스 |
| OpenAI | `AI_PROVIDER=openai`와 `OPENAI_API_KEY` |

`AI_MODEL`로 모델을 선택할 수 있어요. 백엔드와 직접 연결할 경우 두 서비스의 `AI_INTERNAL_KEY`를 같은 값으로 설정해요.

<details>
<summary>AI 서버만 실행하기</summary>

Python 3.11 이상을 사용해요.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
AI_PROVIDER=template .venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8001
```

</details>

## 구현 흐름

| 코드 | 담당 |
| --- | --- |
| [`main.py`](main.py) | 내부 인증, 입력 검증, 세 가지 AI 기능의 HTTP 진입점 |
| [`merchant.py`](merchant.py) | 코디 입력과 태그, 소개 및 맞춤 멘트의 프롬프트와 템플릿 |
| [`model_client.py`](model_client.py) | 제공자별 요청 변환, 공통 출력 검증, 템플릿 전환 |

응답의 `generationMode`로 모델 응답(`MODEL`)과 템플릿 응답(`TEMPLATE`)을 확인해요. 모델이 꺼져 있거나 호출·검증이 실패해도 같은 응답 구조를 반환해요.

## 검증

- `python -m unittest discover` — 외부 호출을 모킹해 모델 어댑터와 템플릿 경로를 검사해요.
- [실제 모델 사전 점검](https://github.com/twin-caravan/backend/blob/main/docs/rehearsal.md#gemini-api로-촬영) — 코디 이미지 두 장, 소개 두 건, 맞춤 멘트 한 건을 호출해요.
