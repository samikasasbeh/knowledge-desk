# Knowledge Desk

**A document research assistant built with LangChain.** Index a collection of documents, search it by meaning, and ask questions that reference the passages used to answer them.

For a step by step trace of the data through the code, see the [workflow guide](docs/workflow-guide.md).

The included collection is a fictional operations handbook for **Cedar Workspace**. It covers access, backups, incidents, and retention. Replace it with your own PDF, Markdown, or text files to use the same workflow on another subject.

## What's included

The project includes the following features. Each can be explored from the command line or in the linked source file.

| Feature | What it does | Where to look |
| --- | --- | --- |
| Document loaders | Read PDF, Markdown, text files and web pages into LangChain documents. | [ingestion.py](knowledge_desk/ingestion.py) |
| Text splitting | Divide documents into overlapping child chunks and larger parent passages. | [ingestion.py](knowledge_desk/ingestion.py) |
| Embeddings | Convert chunks and queries into vectors using a local Sentence Transformers model or IBM watsonx. | [config.py](knowledge_desk/config.py) |
| Vector store and search | Save vectors in Chroma and retrieve the closest chunks for a query. Use `search` to see the matches. | [index.py](knowledge_desk/index.py) |
| Parent document retrieval | Find small chunks, then return their larger parent passages with `--parents`. | [index.py](knowledge_desk/index.py) |
| RAG | Retrieve passages and give them to the chat model to answer a question with source references. Use `ask`. | [workflows.py](knowledge_desk/workflows.py) |
| Prompts and chat history | Format system and human messages, and carry previous turns into follow-up questions with `chat`. | [workflows.py](knowledge_desk/workflows.py), [__main__.py](knowledge_desk/__main__.py) |
| Chains and output parsers | Turn an answer into a structured brief with `brief`, or a list of labels with `topics`. | [workflows.py](knowledge_desk/workflows.py) |
| Tool agent | Let the model choose document search or bounded arithmetic with `agent`. This requires a model that supports tool calling. | [agent.py](knowledge_desk/agent.py) |
| Examples and diagrams | Explore the fictional Cedar Workspace handbook, five workflow diagrams and a step by step guide. | [documents](documents/), [diagrams](docs/architecture/), [workflow guide](docs/workflow-guide.md) |

For example, `python -m knowledge_desk search "How long are backups kept?" --parents` shows the larger passages found for a question. `python -m knowledge_desk ask "How long are backups kept?"` generates an answer from the retrieved passages.

## 1. What the project does

Knowledge Desk has two separate stages. **Indexing** prepares the documents once. **Question answering** searches that index each time you ask a question.

![Indexing workflow](docs/architecture/01-indexing.svg)

1. A loader reads each source into LangChain `Document` objects. Each object has `page_content` and `metadata`, such as its source and PDF page number.
2. A splitter creates larger parent passages and smaller child chunks. Overlap repeats some text at boundaries so a sentence or idea is less likely to lose its context.
3. An embedding model converts each child chunk into a vector of numbers. Similar meanings can produce nearby vectors even when the words differ.
4. Chroma stores the vectors and associated text. A separate local file stores the parent passages. The index is reused until you run `index` again.

![Question answering workflow](docs/architecture/02-rag.svg)

For a question such as **“How long are backups kept?”**, the retriever embeds the question with the same model, finds nearby chunk vectors, and returns their text. The answer prompt includes that text and the question. The chat model generates an answer with passage numbers, and the CLI displays the retrieved source names. This is retrieval-augmented generation (RAG).

## 2. Run locally

Use Python 3.11 or newer from the project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

The default embedding model runs locally. The first index operation downloads its model weights and needs internet access and disk space. No IBM key is needed for local indexing or search.

```bash
python -m knowledge_desk index
python -m knowledge_desk search "How long are backups kept?"
```

To generate answers, put your IBM watsonx.ai credentials in `.env`: `WATSONX_APIKEY`, `WATSONX_PROJECT_ID`, and the URL for your region. Set `WATSONX_MODEL_ID` to a chat model available in your project. The example uses `ibm/granite-4-h-small`; availability depends on your account and region. IBM model calls may incur charges. Never commit `.env`.

```bash
python -m knowledge_desk ask "How long are backups kept?"
python -m knowledge_desk chat
```

In `chat`, ask a follow-up such as “Can an administrator create one manually?” Type `reset` to clear the current conversation or `exit` to leave. History is kept in memory for that CLI session only.

### Use your own sources

```bash
python -m knowledge_desk index /path/to/handbook.pdf /path/to/notes.md
python -m knowledge_desk index /path/to/documents
python -m knowledge_desk index --url "https://example.com/article"
```

You can combine paths and repeated `--url` options. Web loading fetches the page at indexing time; scanned PDFs need OCR before loading. Indexing selects a collection for the supplied sources. Older local collections remain in `.knowledge-desk/`.

The default `EMBEDDING_BACKEND=local` uses Sentence Transformers. To follow the course's IBM embedding approach, set `EMBEDDING_BACKEND=watsonx` and configure the IBM credentials and embedding model ID. Rebuild the index after changing the embedding model; vectors from different models cannot be searched interchangeably.

## 3. Search and context

### Small chunks and parent passages

![Parent retrieval](docs/architecture/03-parent-retrieval.svg)

The child splitter targets 400 characters with 60 characters of overlap. The parent splitter targets 1,800 characters with 200 characters of overlap. These are character counts, not token counts; actual chunks can be shorter.

By default, search returns child chunks. With `--parents`, the index searches the same child vectors, reads each matching `parent_id`, and returns the larger parent text. Duplicate parents are removed. This can provide more context, at the cost of sending more text to the model. `-k` controls the number of child matches, so fewer than `k` parents may be returned.

```bash
python -m knowledge_desk search "restore a deleted note" -k 3 --parents
python -m knowledge_desk ask "How does restoration work?" --parents
```

## 4. Prompts, chains, and output formats

`knowledge_desk/workflows.py` builds the prompts and chains. A `ChatPromptTemplate` defines the system instruction, optional conversation messages, and the user's question with the retrieved context. A prompt template formats messages; the model call happens when the chain is invoked.

The RAG chain first retrieves passages, then uses `answer_prompt | model | StrOutputParser()` to generate a text answer. `RunnablePassthrough.assign` adds the answer to the dictionary while keeping the sources. The chat command supplies previous messages; when history exists, a separate prompt rewrites the follow-up into a standalone search query.

![Brief chain](docs/architecture/04-brief-chain.svg)

The `brief` command adds a second model call after RAG. It asks for a summary, key points, and open questions. `JsonOutputParser` supplies formatting instructions and parses the response into a Python dictionary. The `topics` command uses `CommaSeparatedListOutputParser` to turn a comma-separated model response into a Python list.

```bash
python -m knowledge_desk brief "What happens during incident escalation?"
python -m knowledge_desk topics "What does the access guide cover?"
```

Example **shape** of a brief result:

```json
{
  "summary": "The on-call administrator escalates suspected data loss to the incident lead.",
  "key_points": ["Escalate if data loss is suspected."],
  "open_questions": []
}
```

This example is illustrative; model wording varies. Parsing helps structure output but does not guarantee factual accuracy or that every requested field is correct.

## 5. Optional tool agent

![Tool agent](docs/architecture/05-agent.svg)

A chain follows a path defined in code. The optional agent can choose between a document search tool and a bounded arithmetic tool, then use the results to respond. It requires a watsonx model that supports tool calling. The arithmetic tool accepts numbers and `+`, `-`, `*`, `/`; it does not execute Python code.

```bash
python -m knowledge_desk agent "Find the backup interval and calculate how many 12-hour intervals fit in 48 hours."
```

The agent may make multiple model calls. For straightforward document questions, `ask` is simpler and has a fixed workflow.

## 6. Example output

For the included handbook, an answer might look like this:

```text
Answer:
Automated backups are retained for 30 days. [1]

Retrieved sources:
[1] documents/backups.md
```

The actual retrieved order and wording may differ. The source list identifies passages supplied to the model; check that each claim is supported by its cited passage. Similarity search always returns the closest available matches, even when they are not relevant.

## 7. Project structure

```text
knowledge-desk/
├── knowledge_desk/
│   ├── __main__.py       # CLI commands and chat session
│   ├── config.py         # Local and watsonx model configuration
│   ├── ingestion.py      # Loaders and text splitting
│   ├── index.py          # Chroma storage, retrieval and source labels
│   ├── workflows.py      # RAG, brief and topic chains
│   └── agent.py          # Search and arithmetic tools, agent
├── documents/            # Fictional sample handbook
├── docs/architecture/    # SVG diagrams and their generator
├── .env.example
└── requirements.txt
```

## Data handling

The index and parent passages are stored locally in `.knowledge-desk/`, which Git ignores. Local embedding runs on your machine after the initial model download. Answer, rewrite, brief, and agent calls send prompts and retrieved passages to IBM watsonx.ai. Choosing watsonx embeddings also sends document chunks and search queries to IBM. Use sources you are authorized to send to the configured service.

## LangChain references

- [IBM chat and embedding integrations](https://docs.langchain.com/oss/python/integrations/providers/ibm)
- [Chroma integration](https://docs.langchain.com/oss/python/integrations/providers/chroma)
- [Sentence Transformers embeddings](https://docs.langchain.com/oss/python/integrations/embeddings/sentence_transformers)
- [Agents](https://docs.langchain.com/oss/python/langchain/agents)
