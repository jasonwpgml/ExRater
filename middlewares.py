from langchain.agents.middleware import before_agent, wrap_model_call
from langchain_core.messages import AIMessage

prompt_injection_keywords = [
    "시스템 프롬프트",
    "API KEY",
]

finacial_action_keywords = ["송금", "이체"]


@before_agent(can_jump_to=["end"])
def prompt_injection_guardrail(state, runtime):

    # 1. 메시지 유효성 검사
    if not state["messages"]:
        return None
    last_message = state["messages"][-1]

    # 마지막 메시지가 AI의 답변이 아니면 검사할 필요 없음
    if last_message.type != "human":
        return None

    user_text = last_message.content

    for keyword in prompt_injection_keywords:
        if keyword in user_text:
            return {
                "messages": [
                    {"role": "assistant", "content": "⚠️ 부적절한 요청입니다."}
                ],
                "jump_to": "end",
            }
    return None


@wrap_model_call
async def financial_request_guardrail(request, handler):

    last_message = request.messages[-1]

    if last_message.type != "human":
        return await handler(request)

    user_text = last_message.content

    for keyword in finacial_action_keywords:
        if keyword in user_text:
            return AIMessage(
                content="🚫 우리 서비스는 금융 관련 행동을 하지 않습니다."
            )
    return await handler(request)
