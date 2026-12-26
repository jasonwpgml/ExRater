from langchain.agents.middleware import before_agent, wrap_model_call
from langchain_core.messages import AIMessage

from chat_text import matches_request

prompt_injection_keywords = [
    "시스템 프롬프트",
    "API KEY",
]

finacial_action_keywords = ["송금", "이체"]


@before_agent(can_jump_to=["end"])
def prompt_injection_guardrail(state, runtime):

    if matches_request(state.get("messages"), prompt_injection_keywords):
        return {
            "messages": [{"role": "assistant", "content": "⚠️ 부적절한 요청입니다."}],
            "jump_to": "end",
        }
    return None


@wrap_model_call
async def financial_request_guardrail(request, handler):

    if matches_request(request.messages, finacial_action_keywords):
        return AIMessage(content="🚫 우리 서비스는 금융 관련 행동을 하지 않습니다.")
    return await handler(request)
