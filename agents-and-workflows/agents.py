import re
import asyncio

from dotenv import load_dotenv
from claude_agent_sdk import HookMatcher, query, ClaudeAgentOptions, ResultMessage, AgentDefinition

MAX_TURNS=10
MAX_BUDGET=0.00003

PROMPT = "Crea los archivos a.txt, b.txt, c.txt, d.txt y e.txt, uno por uno, cada uno con su letra adentro"
PROMPT_2 = "Resume que es un agente"
BLOCKED = re.compile(r"(?:^|[\s;&|`(/\"'])uname\s+-h\b")

load_dotenv(override=True)

async def audit_tool_call(input_data, tool_use_id, context):
    with open("audit.log", "a") as log:
        log.write(f"{tool_use_id} {input_data['tool_name']} \n")
    # after it did the action then it will continue
    return {}

async def bash_check(input_data, tool_use_id, context):
    print(f"Hook - Input Data {input_data} ")
    print(f"Hook - Tool Use ID {tool_use_id} ")
    print(f"Hook - Context {context} ")
    tool_input = input_data["tool_input"]
    if BLOCKED.search(tool_input.get("command", "")):
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": (
                    "`uname -h` está bloqueado en este entorno. "
                    "Los demás comandos de Bash sí están permitidos."
                )
            }
        }
    # other bash commands are allowed
    return {}



# async def run_agent_loop():
#     try:
#         async for message in query(
#             prompt=PROMPT,
#             options=ClaudeAgentOptions(
#                 model="anthropic/claude-haiku-5.5",
#                 # max_turns=MAX_TURNS,
#                 # resume="1fbe8aa0-ff3e-4c99-8060-cb62129cb9b6",
#                 max_budget_usd=MAX_BUDGET,
#                 allowed_tools=["Write"]
#             )
#         ):
#             # print(message)
#             if isinstance(message, ResultMessage):
#                 session_id = getattr(message, 'session_id', '-')
#                 subtype = getattr(message, 'subtype', '-')
#                 result = getattr(message, 'result', '-')
#                 turns = getattr(message, 'num_turns', '-')
#                 cost = getattr(message, 'total_cost_usd', '-')
#                 print(f"session id: {session_id} - subtype: {subtype} - cost: {cost} - turns: {turns} - result: {result}")
#     except Exception as e:
#         print(f"Exception: {e}")

async def run_agent_loop():
    try:
        async for message in query(
            prompt="Eres un asistente administrativo y usa tus agentes para buscar y leer los archivos a.txt, b.txt, c.txt luego cambia el contenido de a.txt a 'z'",
            options=ClaudeAgentOptions(
                model="anthropic/claude-haiku-5.5",
                max_turns=MAX_TURNS,
                hooks={
                    "PreToolUse": [
                        HookMatcher(matcher="Bash", hooks=[bash_check], on_failure="block"),
                        HookMatcher(hooks=[audit_tool_call])
                    ]
                },
                agents={"reader": AgentDefinition(
                    description="Busca, Lee, y Edita archivos del proyecto",
                    prompt="Eres un revisor de solo lectura.",
                    # tools=["Read", "Glob", "Grep"],
                )},
                allowed_tools=["Agent", "Read", "Glob", "Grep", "Edit", "Write"],
            )
        ):
            if isinstance(message, ResultMessage):
                session_id = getattr(message, 'session_id', '-')
                subtype = getattr(message, 'subtype', '-')
                result = getattr(message, 'result', '-')
                turns = getattr(message, 'num_turns', '-')
                cost = getattr(message, 'total_cost_usd', '-')
                print(f"session id: {session_id} - subtype: {subtype} - cost: {cost} - turns: {turns} - result: {result}")
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    asyncio.run(run_agent_loop())