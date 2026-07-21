import requests
from langchain.tools import tool


@tool
def get_rates(base: str, quote: str) -> str:
    """두 통화 명칭 base, quote 사이의 환율 출력"""

    url = "https://api.frankfurter.dev/v2/rate/" + base + "/" + quote + "/"
    response = requests.get(url)

    return f"{base}와 {quote}사이의 환율은 {response.text}입니다."
