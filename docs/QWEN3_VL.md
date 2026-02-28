# Qwen3-VL Documentation

This directory contains documentation and examples for integrating Qwen3-VL models into the Director IS-CUT LLM orchestration platform.

## Overview

The project integrates two key Qwen3-VL models:

1. **Qwen3-VL-Embedding**: Generates multimodal embeddings for text, images, and videos
2. **Qwen3-VL-Reranker**: Reranks document-query pairs for relevance scoring

## Available Models

### Embedding Models
- Qwen3-VL-Embedding-2B
- Qwen3-VL-Embedding-8B

### Reranking Models  
- Qwen3-VL-Reranker-2B
- Qwen3-VL-Reranker-8B

Available on:
- [Hugging Face](https://huggingface.co/collections/Qwen/qwen3-vl-embedding)
- [ModelScope](https://modelscope.cn/organization/qwen/qwen3-vl-embedding)

## Integration Guide

### 1. Installation

```bash
# Clone the Qwen3-VL-Embedding repository
git clone https://github.com/QwenLM/Qwen3-VL-Embedding.git
cd Qwen3-VL-Embedding

# Setup environment
bash scripts/setup_environment.sh
source .venv/bin/activate
```

### 2. Model Usage

#### Embedding Model (Transformers)

```python
from src.models.qwen3_vl_embedding import Qwen3VLEmbedder

model = Qwen3VLEmbedder(
    model_name_or_path="./models/Qwen3-VL-Embedding-2B",
    max_length=8192,
    min_pixels=4096,
    max_pixels=1843200,
    total_pixels=7864320,
    fps=1.0,
    max_frames=64
)

inputs = [{
    "text": "A woman playing with her dog on a beach at sunset.",
    "instruction": "Retrieve images or text relevant to the user's query.",
}, {
    "image": "https://qianwen-res.oss-cn-beijing.aliyuncs.com/Qwen-VL/assets/demo.jpeg"
}]

embeddings = model.process(inputs)
```

#### Reranking Model (Transformers)

```python
from src.models.qwen3_vl_reranker import Qwen3VLReranker

model = Qwen3VLReranker(
    model_name_or_path="./models/Qwen3-VL-Reranker-2B"
)

inputs = {
    "instruction": "Retrieve images or text relevant to the user's query.",
    "query": {"text": "A woman playing with her dog on a beach at sunset."},
    "documents": [
        {"text": "A woman shares a joyful moment with her golden retriever..."},
        {"image": "https://qianwen-res.oss-cn-beijing.aliyuncs.com/Qwen-VL/assets/demo.jpeg"}
    ],
    "fps": 1.0,
    "max_frames": 64
}

scores = model.process(inputs)
```

### 3. Input Formats

#### Multimodal Object

A dictionary containing:
- `text`: Text input (string or list of strings)
- `image`: Image input (local path, URL, PIL.Image.Image, or list)
- `video`: Video input (local path, URL, frame sequence, or list)

#### Video Sampling Settings
- `fps`: Frame sampling rate per second (default: 1.0)
- `max_frames`: Maximum number of frames to sample (default: 64)

## Examples

See the `examples/` directory for:
- Text classification, QA, and retrieval
- Image classification, QA, and retrieval
- Video understanding tasks
- End-to-end multimodal RAG pipeline

## API Integration

### Embedding Endpoint
- **Purpose**: Generate semantic embeddings for multi-modal inputs
- **Input**: List of multimodal objects (text, image, video, or combined)
- **Output**: High-dimensional embedding vectors
- **Use Cases**: Initial retrieval stage in RAG, similarity search

### Reranking Endpoint  
- **Purpose**: Score relevance of document-query pairs
- **Input**: Query + list of documents (multi-modal)
- **Output**: Relevance scores for each document
- **Use Cases**: Re-ranking stage in RAG, precision improvement

## Multi-Modal Processing

The Qwen3-VL models support:
- **Text-only**: Standard text embeddings/reranking
- **Image-only**: Image embeddings and image-text matching
- **Video-only**: Video frame extraction and video-text matching
- **Combined**: Mixed modalities (e.g., image+text, video+text)

## Performance

### Embedding Model (8B)
- **MMEB-V2 Overall**: 77.8% (state-of-the-art)
- **MMTEB Overall**: 75.4%
- Supports Matryoshka Representation Learning (MRL) for flexible vector dimensions
- Quantization support for efficient deployment

### Reranking Model (8B)
- **MMEB-V2 Retrieval**: 79.2% average
- **JinaVDR**: 83.6%
- **ViDoRe v3**: 66.7%

## Key Features

1. **Multimodal Versatility**: Text, images, screenshots, videos, and mixed inputs
2. **Unified Representation**: Shared embedding space for cross-modal understanding
3. **High-Precision Reranking**: Pointwise reranking with precise relevance scores
4. **Practicality**: 
   - 30+ language support
   - Customizable instructions
   - Matryoshka Representation Learning (MRL)
   - Quantized embeddings for efficiency

## References

- [Qwen3-VL-Embedding GitHub](https://github.com/QwenLM/Qwen3-VL-Embedding)
- [Qwen3-VL GitHub](https://github.com/QwenLM/Qwen3-VL)
- [Qwen3-VL Paper](https://arxiv.org/pdf/2511.21631)
- [Qwen3-VL Blog](https://qwen.ai/blog?id=99f0335c4ad9ff6153e517418d48535ab6d8afef)

## License

Apache-2.0
