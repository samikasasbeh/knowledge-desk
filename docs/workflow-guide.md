# Workflow guide

This guide follows one question through Knowledge Desk: **“How long are backups kept?”** The examples show the shape of the data; model responses and search rankings can vary.

## 1. Load and split

Run `python -m knowledge_desk index`. The loader in `ingestion.py` reads `documents/backups.md` into a `Document`:

```python
Document(
    page_content="Cedar Workspace creates an automated backup ...",
    metadata={"source": "documents/backups.md"}
)
```

`page_content` is the text. `metadata` tells us where that text came from. A PDF loader also supplies page information. The web loader fetches a page only when indexing it.

`split_documents()` first creates larger parent passages, then splits each parent into smaller child chunks. Each child carries its parent's ID. The child is small enough to match a specific topic; the parent can include the surrounding explanation. Overlap repeats a little text at boundaries.

## 2. Embed and store

In `index.py`, Chroma asks the configured embedding model to turn the child text into vectors. A vector is a list of numbers representing the text in the model's space. It is not a generated answer. Chroma stores the vector with the text and metadata; the parent text is saved separately.

For example, “backup retention” and “how long backups are kept” may land near each other even though the wording differs. The same embedding model must be used for indexing and searching.

## 3. Retrieve

Run `python -m knowledge_desk search "How long are backups kept?"`. The retriever embeds the question and asks Chroma for nearby vectors. It returns matching `Document` objects. At this point no chat model has answered the question.

With `--parents`, the code reads each child's `parent_id` and looks up the larger passage. Without it, the returned text is the child itself. Search results can be irrelevant; being the nearest match does not prove a passage answers the question.

## 4. Build the prompt and answer

Run `python -m knowledge_desk ask "How long are backups kept?"`. In `workflows.py`, the retrieval step turns documents into numbered context and a source list. The prompt template formats that context and the question into chat messages. For example:

```text
System: Answer using only the supplied reference passages ...
Human: Question: How long are backups kept?

Reference passages:
[1] documents/backups.md
Cedar Workspace creates an automated backup ... Backups are retained for 30 days.
```

The model receives those messages and produces a response. `StrOutputParser` extracts text from the model response. The chain keeps the source list alongside the answer, so the reader can check the evidence. The text above is abbreviated; the actual retrieved passage may differ.

## 5. Follow-up questions

Run `python -m knowledge_desk chat`. After the first turn, the CLI stores human and AI messages in a list. A rewrite chain uses that history to turn a follow-up such as “Can an administrator create one manually?” into a standalone search query. The answer chain receives the original question, history and retrieved passages. The history lasts until `reset` or exit.

## 6. Chain outputs into another step

Run `python -m knowledge_desk brief "What happens during incident escalation?"`. The first chain returns a dictionary with `question`, `answer`, `sources` and other working fields. `RunnablePassthrough.assign` sends the answer into a second prompt and adds `brief` to that dictionary. The JSON parser turns the model's JSON text into a Python dictionary.

```text
question → retrieve passages → answer → brief prompt → JSON parser
                                        ↓
                     {answer, sources, brief: {summary, key_points, open_questions}}
```

`topics` uses the same first chain, then asks for labels and parses comma-separated text into a list. A parser organizes the response; it does not check whether the model's claims are true.

The course also shows `LLMChain` and `SequentialChain`. Here, the `|` operator connects steps and `RunnablePassthrough.assign` keeps named outputs for later steps. Both approaches let one step's result become another step's input.

## 7. Let an agent choose a tool

Run `python -m knowledge_desk agent "Find the backup interval and calculate how many intervals fit in 48 hours."`. The agent can choose the `search_knowledge` tool to find the interval and the `arithmetic` tool to calculate. The model may call tools more than once. Tool calling requires a compatible chat model.

The tools are ordinary functions exposed through LangChain's `@tool` decorator. The agent chooses when to call them; LangChain runs the selected tool and sends its result back to the model. The arithmetic function accepts only bounded numeric operations. It cannot run Python commands.

## Code map

| Course concept | Project location |
| --- | --- |
| Chat model and configuration | `knowledge_desk/config.py` |
| Prompt templates and messages | `knowledge_desk/workflows.py` |
| JSON and comma list parsers | `knowledge_desk/workflows.py` |
| Document loaders and splitters | `knowledge_desk/ingestion.py` |
| Embeddings, Chroma and retrievers | `knowledge_desk/config.py`, `knowledge_desk/index.py` |
| Parent and child retrieval | `knowledge_desk/index.py` |
| RAG and sequential chains | `knowledge_desk/workflows.py` |
| Conversation history | `knowledge_desk/__main__.py` |
| Tools and agent | `knowledge_desk/agent.py` |
