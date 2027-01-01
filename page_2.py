import asyncio
import logging
import os
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model

from chat_text import assistant_answer, has_visible_text
from middlewares import prompt_injection_guardrail, financial_request_guardrail
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.sessions import Connection

logger = logging.getLogger("exrater.chat")

st.set_page_config(
    page_title="LLM 대화형 검색",
    page_icon="🗣️",
    layout="wide",
)

st.title("ExRater - 대화형 챗봇")
st.write("왼쪽 사이드바에서 다른 페이지로 이동하세요.")


# 선택 가능한 GPT 모델 목록 (첫 번째가 기본값)
AVAILABLE_MODELS = [
    "gpt-4o-mini",
    "gpt-4o",
    "gpt-4.1-mini",
    "gpt-4.1",
]

try:
    load_dotenv(encoding="utf-8-sig")
except (OSError, ValueError) as error:
    # ValueError covers invalid UTF-8 and the NUL bytes of a UTF-16 file saved
    # without a BOM. Log only the error type: the message may quote the file.
    logger.error("설정 파일을 읽지 못했습니다: %s", type(error).__name__)
    st.error("설정 파일을 읽을 수 없습니다. 파일 권한과 UTF-8 인코딩을 확인해 주세요.")
    st.stop()

# --- API 키 확인 ---
for key_name in ("OPENAI_API_KEY", "PUBLIC_DATA_API_KEY"):
    # `set NAME=value ` in cmd.exe and quoted .env values keep padding that
    # passes the blank check below but breaks the request headers later.
    key_value = os.getenv(key_name, "").strip()
    if key_value and key_value != os.environ[key_name]:
        os.environ[key_name] = key_value

if not os.getenv("OPENAI_API_KEY", "").strip():
    st.error(
        "OPENAI_API_KEY가 설정되지 않았습니다.\n\n"
        "프로젝트 폴더에 `.env` 파일을 만들고 아래를 입력해 주세요: "
    )
    st.stop()

if not os.getenv("PUBLIC_DATA_API_KEY", "").strip():
    st.error("PUBLIC_DATA_API_KEY가 설정되지 않았습니다. `.env`에 추가해 주세요.")
    st.stop()
public_data_api_key = os.environ["PUBLIC_DATA_API_KEY"]

# 모델 설정
st.header("모델 설정")
gpt_model = st.selectbox("사용할 GPT 모델", AVAILABLE_MODELS)


async def create_mcp_agent(model):
    """Load the exchange-rate MCP tools before creating the LangChain agent."""
    connections: dict[str, Connection] = {
        "exrateinfo": {
            "command": r"C:\Users\Admin\Desktop\MCPServer\.venv\Scripts\python.exe",
            # AIDEV-NOTE: This local MCP server provides the exchange-rate source.
            "args": [r"C:\Users\Admin\Desktop\MCPServer\server.py"],
            "transport": "stdio",
        },
        "korea-realestate": {
            "command": "uvx",
            "args": ["korea-realestate-mcp"],
            "transport": "stdio",
            "env": {"PUBLIC_DATA_API_KEY": public_data_api_key},
        },
    }
    client = MultiServerMCPClient(connections)
    mcp_tools = await client.get_tools()
    return create_agent(
        model=model,
        tools=mcp_tools,
        middleware=[prompt_injection_guardrail, financial_request_guardrail],
    )


if st.session_state.get("agent_model") != gpt_model:
    try:
        model = init_chat_model(gpt_model)
        st.session_state.agent = asyncio.run(create_mcp_agent(model))
    except Exception:
        # The page shows a generic message; keep the cause in the server log.
        logger.exception("챗봇을 시작하지 못했습니다.")
        st.error("챗봇을 시작할 수 없습니다. 모델과 MCP 서버 설정을 확인해 주세요.")
        st.stop()
    st.session_state.agent_model = gpt_model
agent = st.session_state.agent

st.session_state.setdefault("messages", [])

# 저장된 대화를 위에서부터 다시 출력
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("time"):
            caption = message["time"]
            if message["role"] == "assistant":
                caption = f"{message.get('model', gpt_model)} · {caption}"
            st.caption(caption)

prompt = st.chat_input("어떤 환율이 궁금하세요?")

if prompt and has_visible_text(prompt):
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M")
    st.session_state.messages.append(
        {"role": "user", "content": prompt, "time": current_time}
    )

    with st.chat_message("user"):
        st.markdown(prompt)
        st.caption(current_time)

    with st.chat_message("assistant"):
        with st.spinner("답변을 생성하는 중입니다..."):
            try:
                response = asyncio.run(
                    agent.ainvoke(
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
                )
                answer = assistant_answer(response)

            except Exception:
                logger.exception("답변을 생성하지 못했습니다.")
                st.error("답변을 생성하지 못했습니다. 잠시 후 다시 시도해 주세요.")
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
