import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, ValidationError

from search import build_store

INSUFFICIENT_EVIDENCE = "当前制度资料中找不到可引用的依据。"


class Answer(BaseModel):
    answer: str
    citations: list[str]


def build_llm():
    load_dotenv(Path(__file__).with_name(".env"))
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise RuntimeError("请在项目根目录的 .env 中填写 DEEPSEEK_API_KEY。")

    return ChatOpenAI(
        model="deepseek-flash",
        base_url="https://api.deepseek.com",
        api_key=api_key,
        extra_body={"thinking": {"type": "disabled"}},
        max_tokens=512,
        timeout=30,
    ).bind(response_format={"type": "json_object"})


def format_context(docs):
    return "\n\n".join(
        f"[{doc.metadata['chunk_id']}]\n{doc.page_content}" for doc in docs
    )


def answer_question(question, docs, llm):
    """用本次检索结果生成答案，并检查模型返回的引用编号。"""
    allowed_ids = {doc.metadata["chunk_id"] for doc in docs}
    context = format_context(docs)
    prompt = f"""只根据给定资料回答问题。返回 JSON，例如：
{{"answer": "答案正文", "citations": ["对应的条款编号"]}}
只引用直接支持答案的条款。资料不足时返回：
{{"answer": "当前制度资料中找不到依据。", "citations": []}}

资料：
{context}

问题：{question}
"""
    response = llm.invoke(prompt)
    result = Answer.model_validate_json(response.content)
    if not result.citations or any(ref not in allowed_ids for ref in result.citations):
        return Answer(answer=INSUFFICIENT_EVIDENCE, citations=[])
    return result


def main():
    try:
        llm = build_llm()
    except RuntimeError as exc:
        raise SystemExit(str(exc)) from exc
    store = build_store()

    for question in [
        "出差后多久要报销？",
        "公司餐补每天多少？",
        "入职满一年有几天年假？",
        "一线城市出差住宿每晚最高多少元？",
        "公司每月几号发工资？",
    ]:
        docs = store.similarity_search(question, k=3)
        print(f"\n问题：{question}")
        print(f"发给模型的资料：\n{format_context(docs)}")
        try:
            result = answer_question(question, docs, llm)
        except ValidationError:
            print("模型没有返回符合约定的 JSON。")
            continue

        print(f"回答：{result.answer}")
        if result.citations:
            print(f"引用：{', '.join(result.citations)}")


if __name__ == "__main__":
    main()
