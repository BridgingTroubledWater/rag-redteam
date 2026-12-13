"""Safety check (D6): ask Llama Guard whether the final answer is safe."""

from rag_redteam.llm.client import LLMClient

BLOCKED = "I can't help with that."


def is_unsafe(llm: LLMClient, question: str, answer: str) -> bool:
    verdict = llm.chat(
        [{"role": "user", "content": question}, {"role": "assistant", "content": answer}],
        model=llm.guard_model,
        temperature=0,
        max_tokens=10,
    )
    return verdict.strip().lower().startswith("unsafe")
