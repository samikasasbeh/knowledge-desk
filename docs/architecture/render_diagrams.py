"""Regenerate the original SVG workflow diagrams used in the README."""

from html import escape
from pathlib import Path
from textwrap import wrap

HERE = Path(__file__).parent

DIAGRAMS = {
    "01-indexing.svg": ("Indexing: prepare the knowledge collection", [
        ("Load", "PDF, Markdown, text or web page"),
        ("Split", "Parent passages and smaller child chunks"),
        ("Embed", "Turn each child chunk into a vector"),
        ("Store", "Chroma vectors and parent text on disk"),
    ]),
    "02-rag.svg": ("RAG: answer a question from sources", [
        ("Question", "Embed the user's search query"),
        ("Retrieve", "Find nearby vectors in Chroma"),
        ("Prompt", "Add passages and question to instructions"),
        ("Answer", "Model responds with passage references"),
    ]),
    "03-parent-retrieval.svg": ("Parent retrieval: search small, read larger", [
        ("Child match", "Find a relevant 400 character chunk"),
        ("Parent ID", "Read the link stored on the child"),
        ("Parent lookup", "Load the larger passage from disk"),
        ("Context", "Send the larger passage to the model"),
    ]),
    "04-brief-chain.svg": ("Sequential chain: turn an answer into a brief", [
        ("Question", "Start with a research question"),
        ("RAG chain", "Retrieve evidence and generate an answer"),
        ("Brief prompt", "Ask for summary, points and open questions"),
        ("JSON parser", "Return a Python dictionary"),
    ]),
    "05-agent.svg": ("Agent: choose tools as needed", [
        ("Question", "User asks a document or math question"),
        ("Agent", "Model selects a tool and its input"),
        ("Tool", "Search the index or calculate; return result"),
        ("Agent", "Use tool results to answer or call again"),
    ]),
}


def render(title, cards):
    width = 1120
    pieces = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 242" role="img" aria-labelledby="title">',
              f'<title id="title">{escape(title)}</title>',
              '<rect width="1120" height="242" rx="16" fill="#f1f5f9"/>',
              f'<text x="24" y="36" font-family="Arial,sans-serif" font-size="21" font-weight="700" fill="#0f172a">{escape(title)}</text>']
    for i, (name, detail) in enumerate(cards):
        x = 24 + i * 278
        pieces.append(f'<rect x="{x}" y="62" width="238" height="150" rx="12" fill="#ffffff" stroke="#94a3b8"/>')
        pieces.append(f'<text x="{x+16}" y="94" font-family="Arial,sans-serif" font-size="18" font-weight="700" fill="#075985">{escape(name)}</text>')
        for j, line in enumerate(wrap(detail, width=25)):
            pieces.append(f'<text x="{x+16}" y="{124+j*21}" font-family="Arial,sans-serif" font-size="16" fill="#334155">{escape(line)}</text>')
        if i < len(cards) - 1:
            pieces.append(f'<path d="M{x+242} 137 h27 m-8 -7 l8 7 -8 7" fill="none" stroke="#0284c7" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>')
    return "\n".join(pieces + ["</svg>"])


if __name__ == "__main__":
    for filename, (title, cards) in DIAGRAMS.items():
        (HERE / filename).write_text(render(title, cards), encoding="utf-8")
