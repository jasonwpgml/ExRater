# ExRater

간단하게 기준 통화와 변환 통화를 선택하고, 입력한 금액의 환산 결과를 확인할 수 있는 Streamlit 환율 조회 웹앱입니다.

## 배포 주소

[https://exrater.streamlit.app/](https://exrater.streamlit.app/)

## 주요 기능

- USD, KRW, JPY, EUR, GBP 통화 선택
- 기준 통화와 변환 통화 조합 선택
- 입력 금액 기준 환산 결과 계산
- Frankfurter API를 사용한 환율 정보 조회
- Streamlit Cloud 배포

## 실행 예시

기본 화면에서 기준 통화, 변환 통화, 금액을 선택합니다.

![ExRater 기본 화면](docs/images/exrater-main.png)

`조회하기` 버튼을 누르면 기준 날짜, 환율, 입력 금액, 환산 금액이 표시됩니다.

![ExRater 환율 조회 결과](docs/images/exrater-result.png)

예시 화면은 `1 USD -> KRW` 조회 결과이며, 환율은 조회 시점에 따라 달라질 수 있습니다.

## 로컬 실행 방법

```bash
pip install -r requirements.txt
streamlit run app.py
```

실행 후 브라우저에서 안내되는 로컬 주소로 접속하면 됩니다.

## 기술 스택

- Python
- Streamlit
- requests
- Frankfurter API
