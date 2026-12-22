"""Command-line chat loop for the coding agent.  Run with:  uv run main.py"""

from agent import build_agent
from config import WORKSPACE_DIR

SHOW_RESULT_CHARS = 300  # how much of each tool result to print


def run_turn(agent, history: list) -> str:
    """Send the conversation to the agent, print each tool step live,
    add the new messages to history, and return the final answer."""
    final_answer = ""
    # stream_mode="updates" yields one chunk every time the LLM or a tool finishes.
    for chunk in agent.stream(
        {"messages": history},
        stream_mode="updates",
        config={"recursion_limit": 40},  # safety stop for endless tool loops
    ):
        for step in chunk.values():
            for message in step.get("messages", []):
                history.append(message)

                if message.type == "ai" and message.tool_calls:
                    for call in message.tool_calls:
                        print(f"🔧 {call['name']}({call['args']})")
                elif message.type == "tool":
                    result = str(message.content)
                    if len(result) > SHOW_RESULT_CHARS:
                        result = result[:SHOW_RESULT_CHARS] + "..."
                    print(f"   ↳ {result}")
                elif message.type == "ai" and message.content:
                    final_answer = message.content
    return final_answer


def main():
    print("🤖 Coding agent ready (model: openai/gpt-oss-120b)")
    print(f"📁 Workspace: {WORKSPACE_DIR}")
    print("Type your request. Type 'exit' to quit.\n")

    agent = build_agent()
    history = []  # remembers the whole conversation

    while True:
        try:
            prompt = input("You > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break
        if not prompt:
            continue
        if prompt.lower() in ("exit", "quit"):
            print("Bye!")
            break

        history.append({"role": "user", "content": prompt})
        try:
            answer = run_turn(agent, history)
            print(f"\n🤖 {answer}\n")
        except Exception as e:  # network errors, rate limits, bad API key...
            print(f"\n❌ Error: {e}\n")


if __name__ == "__main__":
    main()
