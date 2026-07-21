import streamlit as st

import os
from datetime import datetime, timezone
from dotenv import load_dotenv
from openai import OpenAI
from langchain.tools import tool
from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
# import requests

from tools import get_rates

st.set_page_config(
    page_title="LLM 대화형 검색",
    page_icon="🗣️",
    layout="wide",
)

st.title("ExRater - 대화형 챗봇")
st.write("왼쪽 사이드바에서 다른 페이지로 이동하세요.")


DEFAULT_ROOM_NAME = "기본 채팅방"

# 선택 가능한 GPT 모델 목록 (첫 번째가 기본값)
AVAILABLE_MODELS = [
    "gpt-4o-mini",
    "gpt-4o",
    "gpt-4.1-mini",
    "gpt-4.1",
]

load_dotenv()

# --- API 키 확인 ---
if not os.getenv("OPENAI_API_KEY"):
    st.error(
        "OPENAI_API_KEY가 설정되지 않았습니다.\n\n"
        "프로젝트 폴더에 `.env` 파일을 만들고 키를 입력해 주세요. "
    )
    st.stop()

try:
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
except:
    st.error("OpenAI 호출 오류")


# 모델 설정
st.header("모델 설정")
gpt_model = st.selectbox("사용할 GPT 모델", AVAILABLE_MODELS)

model = init_chat_model(gpt_model)


# # 툴 함수
# @tool
# def get_rates(base: str, quote: str) -> str:
#     """두 통화 명칭 base, quote 사이의 환율 출력"""

#     url = "https://api.frankfurter.dev/v2/rate/" + base + "/" + quote + "/"
#     response = requests.get(url)

#     return f"{base}와 {quote}사이의 환율은 {response.text}입니다."


# 챗봇
st.session_state.setdefault("messages", [])
if st.session_state.messages and isinstance(st.session_state.messages[0], str):
    st.session_state.messages = [
        {
            "role": "user" if index % 2 == 0 else "assistant",
            "content": content,
        }
        for index, content in enumerate(st.session_state.messages)
    ]

# 모델 설정
agent = create_agent(model, tools=[get_rates])

# 저장된 대화를 위에서부터 다시 출력
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("time"):
            caption = message["time"]
            if message["role"] == "assistant":
                caption = f"{message.get('model', gpt_model)} · {caption}"
            st.caption(caption)

# 메세지 입력/출력부
prompt = st.chat_input("어떤 환율이 궁금하세요?")

# 대화 입출력부
if prompt:
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M")
    st.session_state.messages.append(
        {"role": "user", "content": prompt, "time": current_time}
    )

    # 유저 메세지
    with st.chat_message("user"):
        st.markdown(prompt)
        st.caption(current_time)

    # 챗봇 메세지
    with st.chat_message("assistant"):
        with st.spinner("답변을 생성하는 중입니다..."):
            try:
                response = agent.invoke(
                    {
                        "messages": [
                            {
                                "role": message["role"],
                                "content": message["content"],
                            }
                            for message in st.session_state.messages
                        ]
                    }
                )
                answer = response["messages"][-1].content

            except Exception as error:
                # 오류 메세지
                error_text = f"API 호출에 실패했습니다: {error}"
                st.error(error_text)
                st.stop()

        st.markdown(answer)
        answer_time = datetime.now().strftime("%Y-%m-%d %H:%M")
        st.caption(f"{gpt_model} · {answer_time}")
        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": answer,
                "model": gpt_model,
                "time": answer_time,
            }
        )
