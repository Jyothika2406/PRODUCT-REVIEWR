"""
Configuration settings for the Product Review Analyzer
Modify these settings to customize the application behavior
"""

# BERT Model Configuration
BERT_CONFIG = {
    # Primary BERT model for sentiment analysis
    "primary_model": "nlptown/bert-base-multilingual-uncased-sentiment",
    
    # Fallback model if primary fails
    "fallback_model": "cardiffnlp/twitter-roberta-base-sentiment-latest",
    
    # Maximum text length for BERT processing (tokens)
    "max_length": 512,
    
    # Batch size for processing multiple reviews
    "batch_size": 16,
    
    # Device preference ("auto", "cpu", "cuda")
    "device": "auto"
}

# Web Scraping Configuration
SCRAPER_CONFIG = {
    # Maximum number of reviews to scrape per product
    "max_reviews_default": 50,
    
    # Request timeout in seconds
    "request_timeout": 10,
    
    # Delay between requests (seconds)
    "request_delay": (1, 3),  # Random delay between 1-3 seconds
    
    # User agent for web requests
    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    
    # Enable/disable actual web scraping (if False, always use sample data)
    "enable_scraping": True
}

# Text Preprocessing Configuration
PREPROCESSING_CONFIG = {
    # Minimum word length to keep
    "min_word_length": 2,
    
    # Maximum text length for processing
    "max_text_length": 1000,
    
    # Enable lemmatization (requires NLTK)
    "enable_lemmatization": True,
    
    # Enable stopword removal
    "remove_stopwords": True,
    
    # Custom stopwords to add
    "custom_stopwords": ["product", "item", "thing", "stuff"],
    
    # Keep numbers in text
    "keep_numbers": True
}

# Database Configuration
DATABASE_CONFIG = {
    # MongoDB connection string (None for auto-detection)
    "mongodb_uri": None,  # e.g., "mongodb://localhost:27017/"
    
    # Database name
    "database_name": "product_reviews",
    
    # Collection name for caching
    "collection_name": "analysis_cache",
    
    # Cache expiration time in hours
    "cache_expiry_hours": 24,
    
    # Enable file-based fallback storage
    "enable_file_fallback": True,
    
    # Directory for file-based cache
    "cache_directory": "cache"
}

# Streamlit UI Configuration
UI_CONFIG = {
    # Page title
    "page_title": "Product Review Analyzer",
    
    # Page icon
    "page_icon": "📊",
    
    # Layout ("centered" or "wide")
    "layout": "wide",
    
    # Default number of reviews to analyze
    "default_max_reviews": 50,
    
    # Maximum number of reviews allowed
    "max_reviews_limit": 100,
    
    # Enable caching by default
    "default_use_cache": True,
    
    # Number of sample reviews to display
    "sample_reviews_count": 3,
    
    # Number of pros/cons to display
    "pros_cons_count": 5,
    
    # Number of top keywords to show
    "top_keywords_count": 10
}

# Analysis Configuration
ANALYSIS_CONFIG = {
    # Confidence threshold for high-confidence predictions
    "high_confidence_threshold": 0.8,
    
    # Minimum number of reviews for reliable analysis
    "min_reviews_for_analysis": 5,
    
    # Weight for sentiment vs rating in overall score calculation
    "sentiment_weight": 0.7,  # 70% sentiment, 30% actual ratings
    
    # Keyword extraction settings
    "keyword_extraction": {
        "min_frequency": 2,  # Minimum times a word must appear
        "max_keywords": 20,  # Maximum keywords to extract
        "min_word_length": 4  # Minimum word length for keywords
    },
    
    # Pros/cons extraction settings
    "pros_cons": {
        "max_items": 10,  # Maximum pros/cons to extract
        "min_confidence": 0.6  # Minimum confidence for pros/cons
    }
}

# Logging Configuration
LOGGING_CONFIG = {
    # Logging level ("DEBUG", "INFO", "WARNING", "ERROR")
    "level": "INFO",
    
    # Log format
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    
    # Enable file logging
    "enable_file_logging": False,
    
    # Log file path
    "log_file": "app.log"
}

# Sample Data Configuration (for demo/fallback)
SAMPLE_DATA_CONFIG = {
    # Number of sample reviews to generate
    "sample_count": 20,
    
    # Rating distribution for sample data (1-5 stars)
    "rating_distribution": {
        1: 0.1,  # 10% 1-star
        2: 0.1,  # 10% 2-star
        3: 0.2,  # 20% 3-star
        4: 0.3,  # 30% 4-star
        5: 0.3   # 30% 5-star
    },
    
    # Sentiment distribution for sample data
    "sentiment_distribution": {
        "positive": 0.5,   # 50% positive
        "neutral": 0.3,    # 30% neutral
        "negative": 0.2    # 20% negative
    }
}

# Export Configuration
EXPORT_CONFIG = {
    # Default export format
    "default_format": "json",
    
    # Available export formats
    "available_formats": ["json", "csv"],
    
    # Include raw review text in exports
    "include_raw_text": True,
    
    # Maximum file size for exports (MB)
    "max_export_size_mb": 10
}

# Performance Configuration
PERFORMANCE_CONFIG = {
    # Enable progress bars
    "show_progress": True,
    
    # Update progress every N items
    "progress_update_interval": 10,
    
    # Enable result caching in Streamlit
    "enable_streamlit_cache": True,
    
    # Cache TTL in seconds
    "cache_ttl": 3600,  # 1 hour
    
    # Maximum concurrent requests for scraping
    "max_concurrent_requests": 5
}

# Feature Flags
FEATURE_FLAGS = {
    # Enable experimental features
    "enable_experimental": False,
    
    # Enable product comparison
    "enable_comparison": False,
    
    # Enable real-time analysis
    "enable_realtime": False,
    
    # Enable advanced visualizations
    "enable_advanced_viz": True,
    
    # Enable export functionality
    "enable_export": True,
    
    # Enable cache management UI
    "enable_cache_management": True
}