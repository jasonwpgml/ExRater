import requests
from langchain.tools import tool


@tool
def get_rates(base: str, quote: str) -> str:
    """
    두 통화 명칭 base, quote 사이의 환율을 기준날짜와 함께 출력
    """

    url = "https://api.frankfurter.dev/v2/rate/" + base + "/" + quote + "/"
    response = requests.get(url)

    return response.text
