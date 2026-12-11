# Twin Caravan AI
Python 3.11 이상. 저장소 안에서 가상환경을 만든 뒤 requirements.txt를 설치합니다.

```sh
python -m uvicorn main:app --host 127.0.0.1 --port 8001
```

OPENAI_API_KEY가 있으면 Responses API로 호출합니다. 기본 AI_MODEL은 gpt-6-luna입니다. 시연 이미지에서 시각 태그 품질이 부족하면 gpt-6.1-terra로 비교할 수 있습니다. 로컬 공식은 같은 코디를 한 번 분석하고 사용자가 확인한 태그를 소개 생성에 재사용하는 것입니다. 키가 없거나 호출에 실패하면 응답의 generationMode는 TEMPLATE입니다. 모델 키는 AI 서버 환경변수로 전달합니다. AI_INTERNAL_KEY는 백엔드와 같은 값으로 설정합니다.

코디 입력은 이 저장소의 가상 이미지 두 장을 assetId로 선택합니다. 실제 모델이 실행되는지는 /health의 설정과 응답 generationMode를 함께 확인합니다.

촬영 전 실제 모델 연결을 점검하려면 두 터미널에 같은 AI_INTERNAL_KEY를 설정하고, AI 서버에 OPENAI_API_KEY를 설정해 실행한 뒤 AI 저장소에서 `python preflight.py`를 실행합니다. 두 가상 코디의 분석 태그, 소개문과 호출 시간을 표시합니다. 템플릿 응답이면 실패로 종료합니다. 이미지 두 장의 분석과 소개, 구매자 연결 멘트까지 실제 모델 API를 다섯 번 호출합니다.

코드에서 `main.py`는 내부 인증과 HTTP 검증을, `merchant.py`는 코디 분석과 소개 문구 조립을, `model_client.py`는 모델 호출과 템플릿 전환을 담당합니다. PR에서 Ruff와 모델 어댑터 테스트를 실행합니다.

## 모델 어댑터

`merchant.py`가 코디 분석, 소개, 맞춤 멘트에 필요한 입력과 템플릿을 준비합니다. `model_client.py`는 공통 출력 스키마를 구성하고, Gemini·Ollama·OpenAI 어댑터가 각 HTTP 형식으로 변환합니다. 출력 형식이 잘못됐거나 모델 호출이 실패하면 동일한 응답 계약으로 템플릿을 반환합니다.

| 시연 모드 | 환경변수 |
| --- | --- |
| Gemini | `AI_PROVIDER=gemini`, `GEMINI_API_KEY` |
| 로컬 Ollama | `AI_PROVIDER=ollama`, 로컬 Ollama 서비스 실행 |
| 템플릿 | `AI_PROVIDER=template` |

`AI_MODEL`로 모델을 선택할 수 있습니다. 키는 로컬 환경변수로 주입합니다. `python -m unittest discover`는 외부 모델 호출을 모킹해 어댑터와 템플릿 경로를 검증합니다.
