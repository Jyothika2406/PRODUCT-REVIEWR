from transformers import pipeline
import logging

logger = logging.getLogger(__name__)

class BERTSentimentAnalyzer:
    """BERT-based sentiment analyzer using HuggingFace Transformers"""

    def __init__(self):
        self.classifier = None
        self._model_name = "none"
        self._load_model()

    def _load_model(self):
        """Load the sentiment pipeline — tries lightest model first for fast startup."""
        # distilbert SST-2 is only ~67 MB and loads in seconds
        models_to_try = [
            "distilbert-base-uncased-finetuned-sst-2-english",
            "nlptown/bert-base-multilingual-uncased-sentiment",
        ]
        for model_name in models_to_try:
            try:
                logger.info(f"Loading model: {model_name}")
                self.classifier = pipeline(
                    "sentiment-analysis",
                    model=model_name,
                    truncation=True,
                    max_length=512,
                )
                self._model_name = model_name
                logger.info(f"Model loaded: {model_name}")
                return
            except Exception as e:
                logger.warning(f"Model {model_name} failed: {e}")
        raise RuntimeError("No sentiment model could be loaded.")

    def predict_sentiment(self, text: str) -> dict:
        """Return {'label': 'positive'|'neutral'|'negative', 'confidence': float}"""
        if not text or not text.strip():
            return {"label": "neutral", "confidence": 0.5}
        try:
            result = self.classifier(text[:512])[0]
            label = self._normalize(result["label"])
            return {"label": label, "confidence": round(result["score"], 4)}
        except Exception as e:
            logger.error(f"Prediction error: {e}")
            return {"label": "neutral", "confidence": 0.5}

    def _normalize(self, label: str) -> str:
        label = label.lower()
        # distilbert SST-2: POSITIVE / NEGATIVE
        # nlptown: '1 star' … '5 stars'
        if any(x in label for x in ["5 star", "4 star", "positive"]):
            return "positive"
        if any(x in label for x in ["1 star", "2 star", "negative"]):
            return "negative"
        return "neutral"

    def get_model_info(self) -> dict:
        return {
            "model_name": getattr(self, "_model_name", "unknown"),
            "device": "cpu",
            "is_loaded": self.classifier is not None,
        }
