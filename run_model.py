from transformers import pipeline
import torch

MODEL_NAME = "Tahsin-Mayeesha/bangla-fake-news-mbert"

device = 0 if torch.cuda.is_available() else -1
print("Using GPU:", torch.cuda.is_available())

classifier = pipeline(
    "text-classification",
    model=MODEL_NAME,
    tokenizer=MODEL_NAME,
    device=device
)

text = "এটি একটি পরীক্ষামূলক সংবাদ।"
print(classifier(text))
