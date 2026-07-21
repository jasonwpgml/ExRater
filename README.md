# ExRater

ExRater는 최신 기준 환율 조회와 AI 대화형 검색을 제공하는 Streamlit 웹앱입니다. 통화와 금액을 직접 선택해 계산하거나, 챗봇에게 자연어로 환율을 물어볼 수 있습니다.

## 바로 사용하기

[ExRater Streamlit 앱](https://exrater.streamlit.app/)

## 주요 기능

- **간단 조회**: USD, KRW, JPY, EUR, GBP 중 기준·변환 통화와 금액을 선택해 환산 결과 확인
- **대화형 챗봇**: 자연어 질문에서 통화 조합을 파악하고 Frankfurter API의 환율 정보로 답변
- **모델 선택**: GPT-4o 및 GPT-4.1 계열 모델 선택 지원
- **대화 기록**: 현재 세션의 질문과 답변, 사용 모델, 응답 시간 표시

## 화면 예시

기본 화면에서 기준 통화, 변환 통화, 금액을 선택합니다.

![ExRater 기본 화면](docs/images/exrater-main.png)

`조회하기` 버튼을 누르면 기준 날짜, 환율, 입력 금액, 환산 금액이 표시됩니다.

![ExRater 환율 조회 결과](docs/images/exrater-result.png)

예시 화면은 `1 USD -> KRW` 조회 결과이며, 환율은 조회 시점에 따라 달라질 수 있습니다.

## 로컬 실행

### 1. 프로젝트 준비

```bash
git clone https://github.com/jasonwpgml/ExRater.git
cd ExRater
python -m venv .venv
```

가상 환경을 활성화한 뒤 의존성을 설치합니다.

```bash
pip install -r requirements.txt
```

### 2. API 키 설정

프로젝트 루트에 `.env` 파일을 만들고 OpenAI API 키를 입력합니다.

```dotenv
OPENAI_API_KEY=your_api_key_here
```

`.env`는 Git 추적에서 제외되어 있습니다. 실제 API 키를 저장소에 커밋하지 마세요.

### 3. 앱 실행

```bash
streamlit run app.py
```

실행 후 브라우저에서 안내되는 로컬 주소로 접속하면 됩니다.

## 프로젝트 구조

```text
ExRater/
├── app.py          # 페이지 탐색 및 앱 진입점
├── page_1.py       # 통화 선택 방식의 간단 조회
├── page_2.py       # AI 대화형 환율 챗봇
├── tools.py        # 챗봇이 사용하는 환율 조회 도구
└── requirements.txt
```

## 기술 스택

- Python, Streamlit
- LangChain, OpenAI API
- Requests, [Frankfurter API](https://frankfurter.dev/)
