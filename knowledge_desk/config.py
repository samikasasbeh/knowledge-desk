"""Configuration and model integrations used by the application."""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
STATE_DIR = ROOT / ".knowledge-desk"
load_dotenv(ROOT / ".env")


def embedding_signature() -> str:
    backend = os.getenv("EMBEDDING_BACKEND", "local").lower()
    if backend == "local":
        return "local:" + os.getenv("LOCAL_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    if backend == "watsonx":
        return ":".join(("watsonx", os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com"),
                         os.getenv("WATSONX_PROJECT_ID", ""),
                         os.getenv("WATSONX_EMBEDDING_MODEL", "ibm/granite-embedding-278m-multilingual")))
    raise ValueError("EMBEDDING_BACKEND must be local or watsonx")


def watsonx_settings() -> dict:
    if not os.getenv("WATSONX_APIKEY") or not os.getenv("WATSONX_PROJECT_ID"):
        raise ValueError("Set WATSONX_APIKEY and WATSONX_PROJECT_ID in .env to use watsonx.")
    return {"url": os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com"),
            "project_id": os.environ["WATSONX_PROJECT_ID"]}


def make_embeddings():
    backend = os.getenv("EMBEDDING_BACKEND", "local").lower()
    if backend == "local":
        from langchain_huggingface import HuggingFaceEmbeddings

        return HuggingFaceEmbeddings(
            model_name=os.getenv("LOCAL_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"),
            model_kwargs={"device": "cpu"}, encode_kwargs={"normalize_embeddings": True},
        )
    if backend == "watsonx":
        from langchain_ibm import WatsonxEmbeddings

        return WatsonxEmbeddings(
            model_id=os.getenv("WATSONX_EMBEDDING_MODEL", "ibm/granite-embedding-278m-multilingual"),
            **watsonx_settings(),
        )
    raise ValueError("EMBEDDING_BACKEND must be local or watsonx")


def make_chat_model():
    from langchain_ibm import ChatWatsonx

    return ChatWatsonx(
        model_id=os.getenv("WATSONX_MODEL_ID", "ibm/granite-4-h-small"),
        params={"temperature": 0.2, "max_tokens": 512},
        **watsonx_settings(),
    )
