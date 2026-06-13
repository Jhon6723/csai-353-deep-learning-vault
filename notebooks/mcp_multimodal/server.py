"""
mcp_multimodal/server.py

FastMCP server exposing:
  Resources : multimodal_dataset  (list of image-text pairs)
  Tools     : search_images(query)  |  ask_about_image(image_id, question)
  Prompts   : multimodal_query_template
"""

import os, sys, json
from pathlib import Path

NOTEBOOK_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(NOTEBOOK_DIR))

import torch
from PIL import Image
from transformers import (
    CLIPModel,
    CLIPProcessor,
    BlipProcessor,
    BlipForQuestionAnswering,
)
from mcp.server.fastmcp import FastMCP

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# ── Load models ─────────────────────────────────────────────────────────────
_clip_model = (
    CLIPModel.from_pretrained("openai/clip-vit-base-patch32").to(DEVICE).eval()  # type: ignore[arg-type]
)
_clip_proc = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
_blip_proc = BlipProcessor.from_pretrained("Salesforce/blip-vqa-base")
_blip_model = (
    BlipForQuestionAnswering.from_pretrained("Salesforce/blip-vqa-base")
    .to(DEVICE)  # type: ignore[arg-type]
    .eval()
)

# ── Dataset ──────────────────────────────────────────────────────────────────
IMG_DIR = Path(__file__).parent.parent / "images" / "lab6"
DATASET = [
    {
        "id": "cat_1",
        "path": "cat_1.jpg",
        "caption": "a photo of a cat resting on a surface",
    },
    {"id": "cat_2", "path": "cat_2.jpg", "caption": "a close-up photo of a cat"},
    {
        "id": "dog_1",
        "path": "dog_1.jpg",
        "caption": "a photo of a dog sitting outdoors",
    },
    {
        "id": "dog_2",
        "path": "dog_2.jpg",
        "caption": "a photo of two dogs playing together",
    },
    {"id": "car_1", "path": "car_1.jpg", "caption": "a photo of a red sports car"},
    {"id": "car_2", "path": "car_2.jpg", "caption": "a photo of a white car on a road"},
    {
        "id": "building_1",
        "path": "building_1.jpg",
        "caption": "a photo of a tall city building",
    },
    {
        "id": "building_2",
        "path": "building_2.jpg",
        "caption": "a photo of modern office buildings",
    },
    {
        "id": "beach_1",
        "path": "beach_1.jpg",
        "caption": "a photo of a sunny tropical beach",
    },
    {
        "id": "beach_2",
        "path": "beach_2.jpg",
        "caption": "a photo of a beach with palm trees",
    },
    {
        "id": "forest_1",
        "path": "forest_1.jpg",
        "caption": "a photo of a dense green forest",
    },
    {
        "id": "forest_2",
        "path": "forest_2.jpg",
        "caption": "a photo of tall trees in a forest",
    },
]


def _load_pil(item: dict) -> Image.Image:
    return Image.open(IMG_DIR / item["path"]).convert("RGB")


def _embed_text(text: str) -> torch.Tensor:
    inp = _clip_proc(text=[text], return_tensors="pt", padding=True).to(DEVICE)
    with torch.no_grad():
        out = _clip_model.get_text_features(**inp)
    f = out.pooler_output if hasattr(out, "pooler_output") else out
    return f / f.norm(dim=-1, keepdim=True)


def _embed_image(img: Image.Image) -> torch.Tensor:
    inp = _clip_proc(images=img, return_tensors="pt").to(DEVICE)
    with torch.no_grad():
        out = _clip_model.get_image_features(**inp)
    f = out.pooler_output if hasattr(out, "pooler_output") else out
    return f / f.norm(dim=-1, keepdim=True)


# Pre-compute image embeddings once at startup
_image_embeddings = {item["id"]: _embed_image(_load_pil(item)) for item in DATASET}

# ── FastMCP app ──────────────────────────────────────────────────────────────
mcp = FastMCP("multimodal-mcp-server")


@mcp.resource("multimodal://dataset")
def multimodal_dataset() -> str:
    """Returns the list of image-text pairs in the dataset as JSON."""
    payload = [{"id": d["id"], "caption": d["caption"]} for d in DATASET]
    return json.dumps(payload, indent=2)


@mcp.tool()
def search_images(query: str, top_k: int = 3) -> str:
    """
    Semantic image search using CLIP embeddings.
    Returns the top-k image IDs and captions most similar to *query*.
    """
    q_emb = _embed_text(query)
    scores = {
        img_id: float((q_emb @ img_emb.T).item())
        for img_id, img_emb in _image_embeddings.items()
    }
    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
    results = []
    for img_id, score in ranked:
        caption = next(d["caption"] for d in DATASET if d["id"] == img_id)
        results.append({"id": img_id, "score": round(score, 4), "caption": caption})
    return json.dumps(results, indent=2)


@mcp.tool()
def ask_about_image(image_id: str, question: str) -> str:
    """
    Visual Question Answering using BLIP.
    Given an *image_id* from the dataset and a natural-language *question*,
    returns a text answer grounded in the image.
    """
    item = next((d for d in DATASET if d["id"] == image_id), None)
    if item is None:
        return json.dumps({"error": f"Unknown image_id: {image_id}"})
    img = _load_pil(item)
    inputs = _blip_proc(img, question, return_tensors="pt").to(DEVICE)
    with torch.no_grad():
        out = _blip_model.generate(**inputs, max_new_tokens=30)
    answer = _blip_proc.decode(out[0], skip_special_tokens=True)
    return json.dumps({"image_id": image_id, "question": question, "answer": answer})


@mcp.prompt()
def multimodal_query_template(topic: str) -> str:
    """
    Generates a two-step multimodal query prompt:
      1. Search for images related to *topic*.
      2. Ask a follow-up VQA question about the best result.
    """
    return (
        f'Step 1 — call search_images(query="{topic}") to find the most relevant image.\n'
        f'Step 2 — call ask_about_image(image_id=<best_id>, question="Describe what you see in detail.").'
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
