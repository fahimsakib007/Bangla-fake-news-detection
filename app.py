from flask import Flask, render_template, request, jsonify
from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
import torch
import time
import re
from scraper import scrape_bangla_news, scrape_single_article_text

app = Flask(__name__)

# --- CONFIGURATION ---
MODEL_NAME = "armansakif/bengali-fake-news"
device = 0 if torch.cuda.is_available() else -1

print(f"Loading {MODEL_NAME}... this may take a moment.")
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME)

# Create the pipeline
clf = pipeline("text-classification", model=model, tokenizer=tokenizer, device=device)
print("Model loaded successfully!")

# --- CACHE SYSTEM ---
CACHE_DURATION = 900  # 15 minutes
cached_articles = []
last_scrape_time = 0

def get_cached_news():
    """Returns cached news if valid, otherwise scrapes fresh news."""
    global cached_articles, last_scrape_time
    current_time = time.time()
    
    if not cached_articles or (current_time - last_scrape_time) > CACHE_DURATION:
        print("Cache expired or empty. Scraping fresh news...")
        try:
            cached_articles = scrape_bangla_news()
            last_scrape_time = current_time
        except Exception as e:
            print(f"Scraper error: {e}")
    else:
        print("Using cached news. Loading instantly...")
        
    return cached_articles

def clean_text(text):
    """Preprocesses text to improve model accuracy by removing noise."""
    # Remove excessive whitespace, newlines, and hidden characters
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

# --- ROUTES ---
@app.route('/')
def home():
    articles = get_cached_news()
    return render_template('index.html', articles=articles)

@app.route('/predict', methods=['POST'])
def predict():
    raw_input_text = request.form['text']
    
    # Preprocess text for better accuracy
    text = clean_text(raw_input_text)
    
    if not text:
        return render_template('index.html', input_text="", articles=get_cached_news())

    # 1. Predict the overall label
    results = clf(text, truncation=True, max_length=512)
    prediction = results[0]
    
    raw_label = prediction['label']
    score = prediction['score']
    
    if raw_label == "LABEL_0":
        label = "Fake"
        status_class = "fake-news"
    else:
        label = "Real"
        status_class = "real-news"

    prediction_text = f"{label} (Confidence: {score:.2f})"
    
    # 2. Extract the "Reason" intelligently based on length
    # Split text by Bengali dari (।), question mark (?), exclamation (!), or comma
    raw_sentences = re.split(r'[।?!]', text)
    sentences = [s.strip() for s in raw_sentences if len(s.strip()) > 10]
    
    highlighted_reason = ""
    reason_type = "Key Influencing Text:"

    # Logic: If it's a short headline (1-2 sentences), don't split it further.
    if len(sentences) <= 2:
        highlighted_reason = text
        reason_type = "Overall Tone (Short Text/Headline):"
    else:
        # Logic: If it's a full article, find the specific sentence that triggered the AI
        max_score = -1
        best_sentence = sentences[0]
        reason_type = "Most Influencing Sentence:"
        
        # Limit to the first 20 sentences for speed
        for sent in sentences[:20]:
            try:
                res = clf(sent, truncation=True, max_length=512)[0]
                sent_raw_label = res['label']
                # If this sentence strongly matches the overall conclusion, track its score
                if sent_raw_label == raw_label:
                    if res['score'] > max_score:
                        max_score = res['score']
                        best_sentence = sent
            except Exception:
                continue
        
        # Add a Bengali dari at the end for readability if it's missing
        highlighted_reason = best_sentence
        if not highlighted_reason.endswith(('।', '?', '!')):
            highlighted_reason += "।"

    articles = get_cached_news()
    
    return render_template('index.html', 
                           prediction_text=prediction_text, 
                           input_text=raw_input_text, 
                           articles=articles,
                           status_class=status_class,
                           highlighted_reason=highlighted_reason,
                           reason_type=reason_type)

@app.route('/get_article_text', methods=['POST'])
def get_article_text():
    """This route is called secretly by JavaScript to fetch deep article text."""
    data = request.get_json()
    url = data.get('url')
    
    if not url:
        return jsonify({'error': 'No URL provided'})
        
    text = scrape_single_article_text(url)
    
    if not text:
        return jsonify({'text': 'Could not extract text automatically. Please open the link and copy-paste manually.'})
        
    return jsonify({'text': text})

if __name__ == "__main__":
    app.run(debug=True)