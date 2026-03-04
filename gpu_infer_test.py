from transformers import pipeline
import torch, time

MODEL_NAME = "Tahsin-Mayeesha/bangla-fake-news-mbert"
device = 0 if torch.cuda.is_available() else -1

clf = pipeline("text-classification", model=MODEL_NAME, tokenizer=MODEL_NAME, device=device)

print("Using GPU:", torch.cuda.is_available())
print("Device:", device)

text = "এটি একটি পরীক্ষামূলক সংবাদ।"

# run multiple times so you can catch it in nvidia-smi
for i in range(500):   # increase from 50 to 500
    out = clf(text)
    if i % 50 == 0:
        print(i, out)
    time.sleep(0.5)    # slow it down more
 # keeps process alive
