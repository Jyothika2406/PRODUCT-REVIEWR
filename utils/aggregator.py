from collections import Counter
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class SentimentAggregator:
    """Aggregate per-review sentiment results into product-level insights."""

    def aggregate_sentiments(self, results: list, product_name: str) -> dict:
        if not results:
            return self._empty(product_name)

        total = len(results)
        counts = Counter(r["sentiment"] for r in results)

        dist = {
            "positive": round(counts.get("positive", 0) / total * 100, 1),
            "neutral":  round(counts.get("neutral",  0) / total * 100, 1),
            "negative": round(counts.get("negative", 0) / total * 100, 1),
        }

        overall_score = self._score(dist, results)
        keywords      = self._keywords(" ".join(r["processed_text"] for r in results))
        pros, cons    = self._pros_cons(results)
        insights      = self._insights(dist, overall_score, total)
        summary       = self._summary(dist, overall_score, total)

        return {
            "product_name":           product_name,
            "timestamp":              datetime.now().isoformat(),
            "total_reviews":          total,
            "overall_score":          overall_score,
            "sentiment_distribution": dist,
            "sentiment_counts":       dict(counts),
            "top_keywords":           keywords,
            "pros":                   pros,
            "cons":                   cons,
            "insights":               insights,
            "summary":                summary,
            "review_sources":         list(set(r.get("source","") for r in results if r.get("source"))),
        }

    # ------------------------------------------------------------------ #
    def _score(self, dist: dict, results: list) -> float:
        weighted = (dist["positive"] / 100 * 5 +
                    dist["neutral"]  / 100 * 3 +
                    dist["negative"] / 100 * 1)
        ratings = [r["rating"] for r in results if r.get("rating") is not None]
        if ratings:
            avg_rating = sum(ratings) / len(ratings)
            return round(weighted * 0.7 + avg_rating * 0.3, 2)
        return round(weighted, 2)

    def _keywords(self, text: str, top_n: int = 15) -> dict:
        skip = {"this","that","with","have","will","from","they","been","were",
                "said","each","which","their","time","would","there","could",
                "other","product","item","thing","stuff","very","just","also",
                "more","some","than","then","when","what","your","about"}
        words = [w for w in text.lower().split() if len(w) > 3 and w not in skip]
        return dict(Counter(words).most_common(top_n))

    def _pros_cons(self, results: list):
        pos_text = " ".join(r["processed_text"] for r in results if r["sentiment"] == "positive")
        neg_text = " ".join(r["processed_text"] for r in results if r["sentiment"] == "negative")

        pros = [f"Good {w}" for w, c in Counter(pos_text.split()).most_common(10) if len(w) > 3 and c > 1][:5]
        cons = [f"Issues with {w}" for w, c in Counter(neg_text.split()).most_common(10) if len(w) > 3 and c > 1][:5]

        if not pros:
            pros = ["Generally positive feedback", "Users seem satisfied"]
        if not cons:
            cons = ["Some negative feedback noted", "Room for improvement"]

        return pros, cons

    def _insights(self, dist: dict, score: float, total: int) -> list:
        out = []
        if dist["positive"] > 60:
            out.append("📈 Overwhelmingly positive feedback")
        elif dist["positive"] > 40:
            out.append("👍 Generally positive customer sentiment")
        elif dist["negative"] > 40:
            out.append("⚠️ Significant negative feedback present")
        else:
            out.append("📊 Mixed customer opinions")

        if score >= 4.0:
            out.append("⭐ High customer satisfaction score")
        elif score >= 3.0:
            out.append("📊 Average customer satisfaction")
        else:
            out.append("📉 Below average customer satisfaction")

        if total < 20:
            out.append("⚠️ Small sample — results may not be fully representative")
        elif total >= 50:
            out.append("✅ Good sample size for reliable analysis")
        return out

    def _summary(self, dist: dict, score: float, total: int) -> str:
        dominant = max(dist, key=dist.get)
        pct = dist[dominant]
        s = f"Based on {total} reviews, overall score is {score}/5.0. "
        s += f"Sentiment is predominantly {dominant} ({pct:.1f}%). "
        if score >= 4.0:
            s += "Strong customer satisfaction."
        elif score >= 3.0:
            s += "Moderate satisfaction with room for improvement."
        else:
            s += "Below-average customer satisfaction."
        return s

    def _empty(self, product_name: str) -> dict:
        return {
            "product_name": product_name,
            "timestamp": datetime.now().isoformat(),
            "total_reviews": 0,
            "overall_score": 0.0,
            "sentiment_distribution": {"positive": 0, "neutral": 0, "negative": 0},
            "sentiment_counts": {},
            "top_keywords": {},
            "pros": [],
            "cons": [],
            "insights": ["No reviews available"],
            "summary": "No review data available.",
        }
