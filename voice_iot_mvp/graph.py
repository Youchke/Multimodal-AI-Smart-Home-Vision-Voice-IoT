import json
import os
from typing import Any, Callable, Dict, List, TypedDict

from dotenv import load_dotenv
from langgraph.graph import END, StateGraph
from openai import APIConnectionError, OpenAI

load_dotenv()

from audio import listen, speak  # noqa: E402
from tools import (  # noqa: E402
    led_on,
    led_off,
    door_open,
    door_close,
    show_temperature,
)
from arduino import init_serial  # noqa: E402

init_serial()

# =====================
# Configuration
# =====================
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/auto")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
if not OPENROUTER_API_KEY:
    raise RuntimeError("OPENROUTER_API_KEY manquant dans le fichier .env")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
OPENROUTER_REFERRER = os.getenv("OPENROUTER_REFERRER")
OPENROUTER_TITLE = os.getenv("OPENROUTER_TITLE")

default_headers = {}
if OPENROUTER_REFERRER:
    default_headers["HTTP-Referer"] = OPENROUTER_REFERRER
if OPENROUTER_TITLE:
    default_headers["X-Title"] = OPENROUTER_TITLE

client = OpenAI(
    base_url=OPENROUTER_BASE_URL,
    api_key=OPENROUTER_API_KEY,
    default_headers=default_headers or None,
)

SYSTEM_PROMPT = """
Tu es un assistant domotique intelligent chargé de piloter une maison connectée.
Tes outils disponibles sont :
- `led_on`: pour allumer la lumière/lampe.
- `led_off`: pour éteindre la lumière/lampe.
- `door_open`: pour ouvrir la porte (servo à 90°).
- `door_close`: pour fermer la porte (servo à 0°).
- `show_temperature`: pour lire et afficher la température.

Ta mission :
1. Interprète l'INTENTION de l'utilisateur, même si la phrase est imparfaite (ex: "Il fait noir" = led_on, "Je veux sortir" = door_open, "voir la lumière" = led_on).
2. Si une intention correspond à un outil, UTILISE-LE.
3. Réponds toujours par une phrase courte et naturelle en français.
4. Si la demande n'a aucun rapport avec la domotique, indique poliment tes capacités.
"""

TOOLS_SCHEMA: List[dict] = [
    {
        "type": "function",
        "function": {
            "name": "led_on",
            "description": "Allume la lampe/LED du salon.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "led_off",
            "description": "Eteint la lampe/LED du salon.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "door_open",
            "description": "Ouvre la porte via le servo.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "door_close",
            "description": "Ferme la porte via le servo.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "show_temperature",
            "description": "Affiche la temperature sur l'ecran OLED.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
]

TOOL_DISPATCH: Dict[str, Callable] = {
    "led_on": led_on,
    "led_off": led_off,
    "door_open": door_open,
    "door_close": door_close,
    "show_temperature": show_temperature,
}


class GraphState(TypedDict):
    messages: List[Dict[str, Any]]
    tool_calls: List[dict]


def _format_tool_call(tool_call) -> dict:
    return {
        "id": tool_call.id,
        "type": tool_call.type,
        "function": {
            "name": tool_call.function.name,
            "arguments": tool_call.function.arguments,
        },
    }


def _call_model(state: GraphState) -> GraphState:
    """
    Noeud modele : appelle l'API chat et stocke la reponse + tool calls.
    """
    try:
        completion = client.chat.completions.create(
            model=OPENROUTER_MODEL,
            messages=state["messages"],
            tools=TOOLS_SCHEMA,
            tool_choice="auto",
            temperature=0.2,
        )
    except APIConnectionError:
        # Propager une erreur lisible pour l'appelant.
        return {
            "messages": state["messages"]
            + [
                {
                    "role": "assistant",
                    "content": (
                        "Erreur de connexion a l'API. Verifie ta connexion internet ou "
                        "l'URL OpenRouter."
                    ),
                }
            ],
            "tool_calls": [],
        }
    except Exception as exc:
        return {
            "messages": state["messages"]
            + [
                {
                    "role": "assistant",
                    "content": f"Erreur lors de l'appel au modele: {exc}",
                }
            ],
            "tool_calls": [],
        }

    message = completion.choices[0].message
    tool_calls = [_format_tool_call(tc) for tc in message.tool_calls or []]

    assistant_message = {
        "role": "assistant",
        "content": message.content,
        "tool_calls": tool_calls or None,
    }

    return {
        "messages": state["messages"] + [assistant_message],
        "tool_calls": tool_calls,
    }


def _call_tools(state: GraphState) -> GraphState:
    """
    Noeud outils : execute les tool calls retournes par le modele.
    """
    tool_messages: List[Dict[str, Any]] = []
    for tool_call in state.get("tool_calls", []):
        name = tool_call["function"]["name"]
        try:
            raw_args = tool_call["function"]["arguments"] or "{}"
            parsed_args = json.loads(raw_args)
            args = parsed_args if isinstance(parsed_args, dict) else {}
        except Exception:
            args = {}

        handler = TOOL_DISPATCH.get(name)
        if handler is None:
            result = "Outil non pris en charge."
        else:
            try:
                result = handler(**args) if args else handler()
            except Exception as exc:
                result = f"Erreur outil: {exc}"

        tool_messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "name": name,
                "content": result,
            }
        )

    return {
        "messages": state["messages"] + tool_messages,
        "tool_calls": [],
    }


def _route_tools(state: GraphState):
    """
    Condition de branchement : si tool_calls a traiter, aller vers le noeud tools.
    """
    if state.get("tool_calls"):
        return "tools"
    return END


def _build_agent_graph():
    workflow = StateGraph(GraphState)
    workflow.add_node("model", _call_model)
    workflow.add_node("tools", _call_tools)
    workflow.set_entry_point("model")
    workflow.add_conditional_edges(
        "model",
        _route_tools,
        {
            "tools": "tools",
            END: END,
        },
    )
    workflow.add_edge("tools", "model")
    return workflow.compile()


agent_graph = _build_agent_graph()


def run_agent(user_input: str) -> str:
    """
    Boucle agent orchestree par LangGraph : modele -> outils -> modele...
    """
    initial_state: GraphState = {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_input},
        ],
        "tool_calls": [],
    }

    result = agent_graph.invoke(initial_state)
    messages = result.get("messages", [])
    for msg in reversed(messages):
        if msg.get("role") == "assistant" and msg.get("content"):
            return msg["content"]
    return "Je n'ai pas de reponse."


if __name__ == "__main__":
    print("-> Agent vocal demarre (Ctrl+C pour arreter)")
    while True:
        try:
            text = listen()
            if not text:
                continue
            reply = run_agent(text)
            speak(reply)
        except KeyboardInterrupt:
            print("-> Arret")
            break
