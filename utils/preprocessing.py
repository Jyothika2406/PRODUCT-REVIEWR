import re
import string
import logging

logger = logging.getLogger(__name__)

# Try to load NLTK components; fall back gracefully
try:
    import nltk
    for pkg in ("punkt", "stopwords", "wordnet", "punkt_tab"):
        try:
            nltk.download(pkg, quiet=True)
        except Exception:
            pass
    from nltk.corpus import stopwords
    from nltk.tokenize import word_tokenize
    from nltk.stem import WordNetLemmatizer
    _STOP_WORDS = set(stopwords.words("english"))
    _LEMMATIZER = WordNetLemmatizer()
    _NLTK_OK = True
except Exception as e:
    logger.warning(f"NLTK not fully available ({e}), using basic preprocessing")
    _STOP_WORDS = {"the","a","an","and","or","but","in","on","at","to","for","of","with","by","is","it","this","that","was","are","be","as","from","have","has","had","not","do","did","will","would","could","should","may","might","shall","can","its","we","you","he","she","they","them","their","our","your","my","his","her"}
    _LEMMATIZER = None
    _NLTK_OK = False


class TextPreprocessor:
    """Clean and normalize review text for BERT input"""

    CONTRACTIONS = {
        "won't": "will not", "can't": "cannot", "n't": " not",
        "'re": " are", "'ve": " have", "'ll": " will",
        "'d": " would", "'m": " am",
    }

    def preprocess_text(self, text: str) -> str:
        if not text or not isinstance(text, str):
            return ""
        text = text.lower()
        for k, v in self.CONTRACTIONS.items():
            text = text.replace(k, v)
        text = re.sub(r"http\S+|www\S+", "", text)
        text = re.sub(r"<.*?>", "", text)
        text = re.sub(r"[^\w\s]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()

        if _NLTK_OK:
            try:
                tokens = word_tokenize(text)
            except Exception:
                tokens = text.split()
            tokens = [t for t in tokens if len(t) > 2 and t not in _STOP_WORDS and t not in string.punctuation]
            if _LEMMATIZER:
                try:
                    tokens = [_LEMMATIZER.lemmatize(t) for t in tokens]
                except Exception:
                    pass
            return " ".join(tokens)
        else:
            tokens = [t for t in text.split() if len(t) > 2 and t not in _STOP_WORDS]
            return " ".join(tokens)

    def extract_keywords(self, text: str, top_n: int = 10) -> list:
        processed = self.preprocess_text(text)
        freq: dict = {}
        for word in processed.split():
            if len(word) > 3:
                freq[word] = freq.get(word, 0) + 1
        return [w for w, _ in sorted(freq.items(), key=lambda x: -x[1])[:top_n]]
