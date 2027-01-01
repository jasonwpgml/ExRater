import logging

import requests
import streamlit as st

from rates import convert_amount, fetch_rate, format_number, validate_amount

logger = logging.getLogger("exrater.lookup")

st.set_page_config(
    page_title="ExRater",
    page_icon="🏠",
    layout="wide",
)

st.title("ExRater")
st.write("왼쪽 사이드바에서 다른 페이지로 이동하세요.")
st.header("환율 조회 웹앱")
st.subheader("간단하게 환율을 조회 할 수 있는 웹앱 입니다.")


st.write("기준 통화와 변환 통화를 선택하세요.")
st.write("[ 예시 : 1 USD(기준통화) = 1500 KRW(변환통화) ]")

base_currency_nations = ["USD", "KRW", "JPY", "EUR", "GBP"]
currency_nations = ["USD", "KRW", "JPY", "EUR", "GBP"]

base_currency = st.selectbox("기준 통화 선택", currency_nations)

st.write("선택한 기준 통화:", base_currency)
currency_nations.remove(base_currency)

currency = st.selectbox("변환 통화 선택", currency_nations)

st.write("선택한 변환 통화:", currency)

amount = st.number_input("선택한 기준 통화 금액", min_value=0.0, value=1.0, step=1.0)

st.write("입력 금액:", amount)


if st.button("조회하기"):
    try:
        validate_amount(amount)
        data = fetch_rate(base_currency, currency)
        rate = data["rate"]
        total = convert_amount(amount, rate)
    except (requests.RequestException, ValueError):
        # The page shows a generic message; keep the cause in the server log.
        logger.exception("환율 조회에 실패했습니다.")
        st.error("금액을 확인하고 잠시 후 다시 조회해 주세요.")
        st.stop()

    st.write("기준 날짜:", data["date"])
    st.metric("환율", f"1 {base_currency} = {format_number(rate)} {currency}")
    st.metric("선택한 기준 통화 금액", f"{format_number(amount)} {base_currency}")
    st.metric("환산 금액", f"{format_number(total)} {currency}")
