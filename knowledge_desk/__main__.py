"""Command line entry point for Knowledge Desk."""

import argparse
import json

from .config import ROOT, make_chat_model
from .index import KnowledgeIndex, build_index, source_label


def print_answer(result):
    print("\nAnswer:\n" + result["answer"])
    print("\nRetrieved sources:")
    for i, source in enumerate(result["sources"], 1):
        print(f"[{i}] {source}")
    if not result["sources"]:
        print("No passages retrieved.")


def main():
    parser = argparse.ArgumentParser(description="Search and ask questions about a document collection.")
    commands = parser.add_subparsers(dest="command", required=True)
    ingest = commands.add_parser("index", help="Load sources and build a persistent index")
    ingest.add_argument("paths", nargs="*", help="PDF, Markdown, text files or directories; defaults to documents/")
    ingest.add_argument("--url", action="append", default=[], help="Web page to index; may be repeated")

    for name in ("search", "ask", "brief", "topics", "chat", "agent"):
        command = commands.add_parser(name)
        if name != "chat":
            command.add_argument("question", help="Quote the question or search query")
        command.add_argument("-k", type=int, default=3, help="Number of child passages to retrieve")
        command.add_argument("--parents", action="store_true", help="Return larger parent passages")
    args = parser.parse_args()

    if args.command == "index":
        paths = args.paths or ([] if args.url else [str(ROOT / "documents")])
        print(json.dumps(build_index(paths, args.url), indent=2))
        return

    if args.k < 1:
        parser.error("-k must be at least 1")
    index = KnowledgeIndex()
    if args.command == "search":
        for i, doc in enumerate(index.search(args.question, args.k, args.parents), 1):
            print(f"\n[{i}] {source_label(doc)}\n{doc.page_content}")
        return

    model = make_chat_model()
    if args.command == "agent":
        from .agent import build_agent

        agent = build_agent(index, model, args.k, args.parents)
        result = agent.invoke({"messages": [{"role": "user", "content": args.question}]},
                              config={"recursion_limit": 12})
        print(result["messages"][-1].content)
        return

    from .workflows import build_brief_chain, build_rag_chain, build_topics_chain
    from langchain_core.messages import AIMessage, HumanMessage

    rag = build_rag_chain(index, model, args.k, args.parents)
    if args.command == "chat":
        history = []
        print("Ask about the documents. Type 'exit' to leave or 'reset' to clear history.")
        while True:
            try:
                question = input("\nYou: ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if question.lower() == "exit":
                break
            if question.lower() == "reset":
                history.clear()
                continue
            if not question:
                continue
            result = rag.invoke({"question": question, "history": history})
            print_answer(result)
            history.extend([HumanMessage(content=question), AIMessage(content=result["answer"])])
        return

    chain = rag
    if args.command == "brief":
        chain = build_brief_chain(rag, model)
    elif args.command == "topics":
        chain = build_topics_chain(rag, model)
    result = chain.invoke({"question": args.question, "history": []})
    print_answer(result)
    if args.command in ("brief", "topics"):
        print(f"\n{args.command.title()}:\n" + json.dumps(result[args.command], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, FileNotFoundError) as exc:
        raise SystemExit(str(exc)) from exc
