# Experimental ML Tools

Machine learning and embedding-based analysis tools for translation quality and content comparison.

## Tools

### test_load_model.py
Test loading and initialization of embedding models.
```bash
python test_load_model.py [--model <model_name>]
```

### run_embeddings_on_ambiguous.py
Compute semantic embeddings on ambiguous translation pairs to detect actual duplicates.
```bash
python run_embeddings_on_ambiguous.py <pairs_csv> [--model <model_name>] [--output <output_file>]
```

### summarize_embeddings.py
Summarize and analyze embedding similarity results across translation pairs.
```bash
python summarize_embeddings.py <embeddings_csv> [--threshold <similarity_score>]
```

## Dependencies

- `transformers` – Hugging Face models
- `torch` – PyTorch (may be required)
- `numpy` – Numerical computation
- `pandas` – Data handling

## Models Supported

- Sentence transformers (semantic similarity)
- BERT-based models
- Multilingual embeddings

## Use Cases

- Detect semantic duplicates vs. translation pairs
- Rank translation quality
- Identify similar content across documents
- Advanced similarity scoring beyond word counts

## ⚠️ Experimental Status

These tools are experimental and may:
- Require large model downloads
- Need GPU for fast processing
- Produce different results across model versions

## Notes

- First run downloads the model (~500MB)
- Requires active internet connection initially
- GPU recommended for batch processing
