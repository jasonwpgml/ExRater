import json

import requests
from langchain.tools import tool

from rates import fetch_rate


@tool
def get_rates(base: str, quote: str) -> str:
    """
    두 통화 명칭 base, quote 사이의 환율을 기준날짜와 함께 출력
    """

    try:
        return json.dumps(fetch_rate(base, quote), ensure_ascii=False)
    except (requests.RequestException, ValueError):
        return "환율 정보를 조회할 수 없습니다."
