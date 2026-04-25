# Multi-Platform Product Review Analyzer using BERT

A comprehensive web application that analyzes product reviews using advanced BERT sentiment analysis to provide actionable insights about customer opinions.

## 🚀 Features

- **Smart Review Collection**: Web scraping with fallback to sample data
- **Advanced AI Analysis**: BERT-based sentiment analysis using HuggingFace Transformers
- **Comprehensive Insights**: Sentiment distribution, pros/cons, keyword extraction
- **Interactive Dashboard**: Beautiful Streamlit interface with charts and visualizations
- **Caching System**: MongoDB/file-based caching for improved performance
- **Export Functionality**: Download analysis results as JSON

## 📋 Requirements

- Python 3.8+
- MongoDB (optional - will use file-based storage if not available)
- Internet connection for BERT model download

## 🛠️ Installation

1. **Clone or download the project files**

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Optional: Install MongoDB** (for caching)
   - Download from [MongoDB Community Server](https://www.mongodb.com/try/download/community)
   - Or use Docker: `docker run -d -p 27017:27017 mongo`

## 🚀 Usage

1. **Start the application:**
   ```bash
   streamlit run app.py
   ```

2. **Open your browser** and navigate to `http://localhost:8501`

3. **Enter a product name or URL** in the input field

4. **Click "Analyze Reviews"** and wait for the analysis to complete

5. **View the results:**
   - Overall sentiment score
   - Sentiment distribution pie chart
   - Top keywords and frequency
   - Pros and cons
   - Sample reviews
   - Export options

## 📁 Project Structure

```
├── app.py                 # Main Streamlit application
├── requirements.txt       # Python dependencies
├── model/
│   └── bert_model.py     # BERT sentiment analysis model
├── utils/
│   ├── scraper.py        # Web scraping utilities
│   ├── preprocessing.py  # Text preprocessing
│   └── aggregator.py     # Results aggregation
├── database/
│   └── db.py            # Database management
└── cache/               # File-based cache (auto-created)
```

## 🔧 Configuration

### Sidebar Options
- **Maximum reviews**: Adjust the number of reviews to analyze (10-100)
- **Use cached results**: Enable/disable caching for faster repeated analysis

### Database Configuration
The application automatically detects MongoDB availability:
- **MongoDB available**: Uses MongoDB for caching
- **MongoDB unavailable**: Falls back to file-based caching in `cache/` directory

## 🎯 How It Works

1. **Input Processing**: Accepts product names or URLs
2. **Review Collection**: 
   - Attempts web scraping for real reviews
   - Falls back to realistic sample data if scraping fails
3. **Text Preprocessing**: 
   - Cleans and normalizes text
   - Removes stopwords and special characters
   - Tokenization and lemmatization
4. **BERT Analysis**: 
   - Uses pre-trained BERT model for sentiment classification
   - Provides confidence scores for each prediction
5. **Aggregation**: 
   - Calculates overall sentiment distribution
   - Extracts keywords and generates pros/cons
   - Creates comprehensive insights
6. **Visualization**: 
   - Interactive charts and metrics
   - Sample reviews with confidence scores
   - Export functionality

## 🧠 AI Models Used

- **Primary**: `nlptown/bert-base-multilingual-uncased-sentiment`
- **Fallback**: `cardiffnlp/twitter-roberta-base-sentiment-latest`

Models are automatically downloaded on first use.

## 📊 Sample Output

The application provides:
- **Overall Score**: 1-5 star rating based on sentiment analysis
- **Sentiment Distribution**: Percentage breakdown of positive/negative/neutral
- **Top Keywords**: Most frequently mentioned terms
- **Pros & Cons**: Extracted from positive and negative reviews
- **Sample Reviews**: Representative reviews with confidence scores
- **Insights**: AI-generated observations about the product

## 🔍 Supported Websites

The scraper attempts to extract reviews from:
- Amazon (basic implementation)
- Generic websites with review content
- Falls back to sample data for demonstration

## 🚨 Important Notes

- **Web Scraping**: Keep scraping respectful and within website terms of service
- **Sample Data**: When real scraping fails, realistic sample data is used for demonstration
- **Model Loading**: First run may take longer due to BERT model download
- **Performance**: Analysis time depends on number of reviews and hardware

## 🛠️ Troubleshooting

### Common Issues:

1. **"No module named 'transformers'"**
   ```bash
   pip install transformers torch
   ```

2. **NLTK data missing**
   - The app automatically downloads required NLTK data
   - If issues persist, manually run:
   ```python
   import nltk
   nltk.download('punkt')
   nltk.download('stopwords')
   nltk.download('wordnet')
   ```

3. **MongoDB connection issues**
   - App will automatically fall back to file-based storage
   - Check MongoDB is running: `mongod --version`

4. **Memory issues with BERT**
   - Reduce batch size in model configuration
   - Use CPU instead of GPU if memory limited

## 🔮 Future Enhancements

- Enhanced web scraping for more platforms
- Real-time review monitoring
- Comparative analysis between products
- Advanced visualization options
- API endpoints for integration
- Multi-language support

## 📄 License

This project is for educational and demonstration purposes. Please respect website terms of service when scraping.

## 🤝 Contributing

Feel free to submit issues, feature requests, or pull requests to improve the application.

---

**Happy Analyzing! 🎉**