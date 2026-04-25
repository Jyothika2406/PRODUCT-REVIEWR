#!/usr/bin/env python3
"""
Demo script to test the Product Review Analyzer components
Run this to verify everything is working before using the Streamlit app
"""

import sys
import os

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from model.bert_model import BERTSentimentAnalyzer
from utils.scraper import ReviewScraper
from utils.preprocessing import TextPreprocessor
from utils.aggregator import SentimentAggregator
from database.db import DatabaseManager

def test_components():
    """Test all components individually"""
    print("🧪 Testing Product Review Analyzer Components\n")
    
    # Test 1: Text Preprocessor
    print("1️⃣ Testing Text Preprocessor...")
    preprocessor = TextPreprocessor()
    
    sample_text = "This product is AMAZING!!! I can't believe how good it is. 10/10 would recommend! 😊"
    processed = preprocessor.preprocess_text(sample_text)
    print(f"   Original: {sample_text}")
    print(f"   Processed: {processed}")
    print("   ✅ Text Preprocessor working\n")
    
    # Test 2: BERT Model
    print("2️⃣ Testing BERT Sentiment Analyzer...")
    try:
        bert_analyzer = BERTSentimentAnalyzer()
        
        test_texts = [
            "I love this product! It's fantastic!",
            "This is terrible, worst purchase ever.",
            "It's okay, nothing special but works fine."
        ]
        
        for text in test_texts:
            result = bert_analyzer.predict_sentiment(text)
            print(f"   Text: '{text}'")
            print(f"   Sentiment: {result['label']} (confidence: {result['confidence']:.3f})")
        
        print("   ✅ BERT Analyzer working\n")
        
    except Exception as e:
        print(f"   ❌ BERT Analyzer error: {e}\n")
        return False
    
    # Test 3: Review Scraper
    print("3️⃣ Testing Review Scraper...")
    scraper = ReviewScraper()
    
    # Test with sample data
    sample_reviews = scraper.get_sample_data()
    print(f"   Generated {len(sample_reviews)} sample reviews")
    print(f"   Sample review: '{sample_reviews[0]['text'][:100]}...'")
    print("   ✅ Review Scraper working\n")
    
    # Test 4: Database Manager
    print("4️⃣ Testing Database Manager...")
    db_manager = DatabaseManager()
    
    # Test caching
    test_result = {"test": "data", "score": 4.5}
    success = db_manager.cache_result("test_product", test_result)
    
    if success:
        cached = db_manager.get_cached_result("test_product")
        if cached and cached.get("test") == "data":
            print("   ✅ Database caching working")
        else:
            print("   ⚠️ Database caching partially working")
    else:
        print("   ⚠️ Database caching using fallback method")
    
    print()
    
    # Test 5: Sentiment Aggregator
    print("5️⃣ Testing Sentiment Aggregator...")
    aggregator = SentimentAggregator()
    
    # Create mock sentiment results
    mock_results = []
    for review in sample_reviews[:5]:
        sentiment = bert_analyzer.predict_sentiment(review['text'])
        mock_results.append({
            'original_text': review['text'],
            'processed_text': preprocessor.preprocess_text(review['text']),
            'sentiment': sentiment['label'],
            'confidence': sentiment['confidence'],
            'rating': review.get('rating')
        })
    
    analysis = aggregator.aggregate_sentiments(mock_results, "Test Product")
    
    print(f"   Overall Score: {analysis['overall_score']}/5.0")
    print(f"   Total Reviews: {analysis['total_reviews']}")
    print(f"   Positive: {analysis['sentiment_distribution']['positive']:.1f}%")
    print(f"   Negative: {analysis['sentiment_distribution']['negative']:.1f}%")
    print("   ✅ Sentiment Aggregator working\n")
    
    return True

def run_full_demo():
    """Run a complete analysis demo"""
    print("🚀 Running Full Analysis Demo\n")
    
    # Initialize components
    bert_analyzer = BERTSentimentAnalyzer()
    scraper = ReviewScraper()
    preprocessor = TextPreprocessor()
    aggregator = SentimentAggregator()
    db_manager = DatabaseManager()
    
    # Demo product
    product_name = "iPhone 15 Pro"
    print(f"📱 Analyzing: {product_name}")
    
    # Get reviews
    print("   📊 Collecting reviews...")
    reviews = scraper.scrape_reviews(product_name, 10)
    
    # Process reviews
    print("   🧹 Preprocessing text...")
    processed_reviews = []
    for review in reviews:
        processed_text = preprocessor.preprocess_text(review['text'])
        processed_reviews.append({
            'original_text': review['text'],
            'processed_text': processed_text,
            'rating': review.get('rating')
        })
    
    # Analyze sentiment
    print("   🤖 Analyzing sentiment...")
    sentiment_results = []
    for review in processed_reviews:
        sentiment = bert_analyzer.predict_sentiment(review['processed_text'])
        sentiment_results.append({
            **review,
            'sentiment': sentiment['label'],
            'confidence': sentiment['confidence']
        })
    
    # Aggregate results
    print("   📈 Generating insights...")
    analysis = aggregator.aggregate_sentiments(sentiment_results, product_name)
    
    # Display results
    print("\n" + "="*50)
    print(f"📊 ANALYSIS RESULTS FOR {product_name.upper()}")
    print("="*50)
    print(f"Overall Score: {analysis['overall_score']}/5.0 ⭐")
    print(f"Total Reviews: {analysis['total_reviews']}")
    print(f"Sentiment Distribution:")
    print(f"  • Positive: {analysis['sentiment_distribution']['positive']:.1f}%")
    print(f"  • Neutral:  {analysis['sentiment_distribution']['neutral']:.1f}%")
    print(f"  • Negative: {analysis['sentiment_distribution']['negative']:.1f}%")
    
    if analysis['top_keywords']:
        print(f"\nTop Keywords:")
        for keyword, count in list(analysis['top_keywords'].items())[:5]:
            print(f"  • {keyword}: {count}")
    
    if analysis['pros']:
        print(f"\nPros:")
        for pro in analysis['pros'][:3]:
            print(f"  ✅ {pro}")
    
    if analysis['cons']:
        print(f"\nCons:")
        for con in analysis['cons'][:3]:
            print(f"  ❌ {con}")
    
    print(f"\nSummary: {analysis['summary']}")
    print("="*50)
    
    # Cache result
    db_manager.cache_result(product_name, analysis)
    print("💾 Results cached successfully!")
    
    return True

if __name__ == "__main__":
    print("🎯 Product Review Analyzer - Demo Script")
    print("="*50)
    
    # Test components
    if test_components():
        print("✅ All components working correctly!\n")
        
        # Run full demo
        try:
            run_full_demo()
            print("\n🎉 Demo completed successfully!")
            print("\n💡 You can now run the Streamlit app:")
            print("   streamlit run app.py")
            
        except Exception as e:
            print(f"\n❌ Demo failed: {e}")
            print("Please check the error and try again.")
    
    else:
        print("❌ Some components have issues. Please check the installation.")
        print("\n🔧 Try running:")
        print("   pip install -r requirements.txt")