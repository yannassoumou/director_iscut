# Qwen3-VL Examples

This directory contains example implementations for using Qwen3-VL models within the Director IS-CUT platform.

## Example Files

### 1. Embedding Examples

#### `text_classification.py`
- **Dataset**: AG News (4 categories: World, Sports, Business, Sci/Tech)
- **Task**: Classify news articles using embedding similarity
- **Key Functions**:
  - `encode_corpus()`: Batch encode label embeddings
  - `retrieve_topk()`: Find most similar labels
  - `evaluate_accuracy()`: Calculate classification accuracy

#### `text_retrieval.py`
- **Dataset**: MS MARCO
- **Task**: Passage retrieval for queries
- **Key Functions**:
  - Build corpus of unique passages
  - Encode queries and compute similarity scores
  - Evaluate retrieval performance (MRR, Hit@K)

#### `image_classification.py`
- **Dataset**: CIFAR-10 (10 categories)
- **Task**: Image classification using text label embeddings
- **Key Functions**:
  - Encode image embeddings
  - Match images to label embeddings
  - Visualize results with confidence scores

#### `video_understanding.py`
- **Dataset**: Custom video datasets
- **Task**: Video classification and retrieval
- **Key Functions**:
  - Extract frames from videos
  - Sample frames at specified FPS
  - Encode video embeddings with frame aggregation

### 2. Reranking Examples

#### `rerank_text.py`
- **Task**: Rerank passages for query relevance
- **Input**: Query + list of passages
- **Output**: Relevance scores for each passage
- **Metrics**: NDCG, MRR, Hit@K

#### `rerank_image.py`
- **Task**: Rerank images for query relevance
- **Input**: Query (text/image) + list of images
- **Output**: Relevance scores
- **Use Case**: Image search refinement

### 3. RAG Pipeline Examples

#### `multimodal_rag.py`
End-to-end RAG pipeline combining:
1. **Embedding Model**: Initial retrieval from large corpus
2. **Reranking Model**: Re-rank top-K candidates
3. **Qwen3-VL**: Generate final answer

**Pipeline Steps**:
1. Encode document corpus with embedding model
2. Encode query and retrieve top-K documents
3. Rerank top-K documents with reranker model
4. Select top-N documents for answer generation
5. Generate answer using Qwen3-VL

#### `multimodal_rag_with_video.py`
Extended RAG pipeline supporting video documents:
- Extract frames from video documents
- Encode video embeddings
- Handle mixed text+video corpora

## Usage Examples

### Text Classification

```python
from qwen3_vl_embedding import Qwen3VLEmbedder

# Load model
embedder = Qwen3VLEmbedder(
    model_name_or_path="./models/Qwen3-VL-Embedding-2B"
)

# Encode labels
labels = ["World", "Sports", "Business", "Sci/Tech"]
label_inputs = [{"text": label} for label in labels]
label_embeddings = embedder.process(label_inputs)

# Encode query
query = "Stock market reaches all-time high"
query_input = [{"text": query}]
query_embedding = embedder.process(query_input)

# Find most similar labels
similarities = query_embedding @ label_embeddings.T
top_label_idx = similarities.argmax()
print(f"Predicted label: {labels[top_label_idx]}")
```

### RAG Pipeline

```python
from qwen3_vl_embedding import Qwen3VLEmbedder
from qwen3_vl_reranker import Qwen3VLReranker

# Initialize models
embedder = Qwen3VLEmbedder(model_name_or_path="./models/Qwen3-VL-Embedding-2B")
reranker = Qwen3VLReranker(model_name_or_path="./models/Qwen3-VL-Reranker-2B")

# Step 1: Encode corpus
corpus = ["Document 1", "Document 2", "Document 3"]
corpus_embeddings = embedder.process([{"text": doc} for doc in corpus])

# Step 2: Encode query and retrieve top-K
query = "What is the capital of France?"
query_embedding = embedder.process([{"text": query}])
top_k_indices = retrieve_topk(query_embedding, corpus_embeddings, k=10)

# Step 3: Rerank
documents = [corpus[i] for i in top_k_indices]
rerank_input = {
    "query": {"text": query},
    "documents": [{"text": doc} for doc in documents]
}
reranked_scores = reranker.process(rerank_input)

# Step 4: Select top-N and generate answer
top_n_indices = [top_k_indices[i] for i in np.argsort(reranked_scores)[-3:]]
relevant_docs = [corpus[i] for i in top_n_indices]

# Generate answer (using Qwen3-VL chat)
answer = generate_answer(query, relevant_docs)
```

### Multi-Modal Input

```python
# Text + Image
inputs = [{
    "text": "Describe this image",
    "image": "https://example.com/image.jpg"
}]

# Video
inputs = [{
    "video": "path/to/video.mp4",
    "fps": 2.0,
    "max_frames": 32
}]

# Mixed Modalities
inputs = [{
    "text": "Question about image and video",
    "image": "path/to/image.jpg",
    "video": "path/to/video.mp4"
}]
```

## Performance Optimization

### Batch Processing
```python
# Process in batches for large corpora
def encode_corpus_batched(embedder, inputs, batch_size=8):
    embeddings = []
    for i in range(0, len(inputs), batch_size):
        batch = inputs[i:i+batch_size]
        batch_emb = embedder.process(batch)
        embeddings.append(batch_emb)
    return torch.cat(embeddings, dim=0)
```

### Video Frame Sampling
```python
# Control frame sampling
inputs = [{
    "video": "path/to/video.mp4",
    "fps": 1.0,        # 1 frame per second
    "max_frames": 64   # Maximum 64 frames
}]
```

### Pixel Budget Control
```python
# Limit image resolution
inputs = [{
    "image": "path/to/image.jpg",
    "min_pixels": 4096,
    "max_pixels": 1843200  # ~1350x1350
}]
```

## Integration with Director IS-CUT

The examples can be integrated into the Director IS-CUT platform as:

1. **API Endpoints**: Wrap Qwen3-VL models as REST endpoints
2. **Service Layer**: Create embedding/reranking services
3. **UI Components**: Build frontend for multi-modal inputs
4. **Health Monitoring**: Track model performance and latency

## Dependencies

```
transformers>=4.57.0
torch>=2.0.0
Pillow
decord (optional, for video)
```

## References

- [Qwen3-VL-Embedding Examples](https://github.com/QwenLM/Qwen3-VL-Embedding/tree/main/examples)
- [Qwen3-VL Cookbooks](https://github.com/QwenLM/Qwen3-VL/tree/main/cookbooks)
