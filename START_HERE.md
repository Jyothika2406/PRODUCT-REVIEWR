# 🚀 Quick Start Guide - Product Review Analyzer

## ✅ Your MongoDB Atlas is Connected!
Connection String: `mongodb+srv://svljyothikanookala_db_user:Jyothika2406@cluster0.xkebkzo.mongodb.net/`

## 📦 Installation (One-Time Setup)

```bash
# Install all dependencies
py -3 -m pip install flask flask-cors pymongo requests beautifulsoup4 pandas numpy nltk plotly transformers torch --index-url https://download.pytorch.org/whl/cpu
```

## 🎯 Running the Application

### Option 1: Flask Backend (Recommended - Modern Web UI)

```bash
# Start the Flask server
py -3 backend/app.py
```

Then open your browser to: **http://localhost:5000**

### Option 2: Streamlit Frontend (Data Science UI)

```bash
# Start Streamlit
py -3 -m streamlit run app.py
```

Then open your browser to: **http://localhost:8501**

## 🌐 Using the Application

1. **Enter a product name** (e.g., "iPhone 15 Pro", "Samsung Galaxy S24")
2. **Click "Analyze"**
3. **Wait for BERT AI analysis** (first run downloads 669MB model - takes 5-10 minutes)
4. **View results:**
   - Overall sentiment score
   - Sentiment distribution charts
   - Top keywords
   - Pros & Cons
   - Sample reviews with confidence scores

## 💡 Features

✅ **BERT AI Sentiment Analysis** - Advanced NLP model  
✅ **MongoDB Atlas Integration** - Cloud database caching  
✅ **Beautiful Web Interface** - Modern, responsive design  
✅ **Real-time Analysis** - Live progress tracking  
✅ **Export Results** - Download JSON reports  
✅ **Smart Caching** - Faster repeated queries  

## 🔧 Troubleshooting

### BERT Model Download is Slow
- **First run only**: Downloads 669MB model from HuggingFace
- **Takes**: 5-10 minutes depending on internet speed
- **Cached**: Subsequent runs are instant

### MongoDB Connection Issues
- App automatically falls back to file-based caching
- Check `cache/` folder for cached results

### Port Already in Use
```bash
# Flask (port 5000)
netstat -ano | findstr :5000
taskkill /PID <PID> /F

# Streamlit (port 8501)
netstat -ano | findstr :8501
taskkill /PID <PID> /F
```

## 📁 Project Structure

```
├── backend/
│   ├── app.py              # Flask server
│   ├── templates/
│   │   └── index.html      # Web UI
│   └── static/
│       └── js/app.js       # Frontend JavaScript
├── model/
│   └── bert_model.py       # BERT sentiment analyzer
├── utils/
│   ├── scraper.py          # Review scraper
│   ├── preprocessing.py    # Text preprocessing
│   └── aggregator.py       # Results aggregation
├── database/
│   └── db.py              # MongoDB Atlas manager
├── app.py                  # Streamlit app
└── requirements.txt        # Dependencies
```

## 🎨 Screenshots

### Flask Web Interface
- Modern gradient header
- Real-time progress bars
- Interactive charts (Chart.js)
- Responsive design

### Streamlit Interface
- Data science focused
- Plotly visualizations
- Sidebar configuration

## 🔐 Security Note

Your MongoDB credentials are embedded in `database/db.py`. For production:
1. Move credentials to environment variables
2. Use `.env` file with `python-dotenv`
3. Add `.env` to `.gitignore`

## 📊 Sample Products to Try

- "iPhone 15 Pro"
- "Samsung Galaxy S24"
- "Sony WH-1000XM5"
- "MacBook Pro M3"
- "Nintendo Switch"

## 🆘 Need Help?

1. Check if Python 3.8+ is installed: `py -3 --version`
2. Verify dependencies: `py -3 -m pip list`
3. Test MongoDB: `py -3 test_mongo.py`
4. Check server logs in terminal

## 🎉 Enjoy Analyzing Reviews!

The application uses state-of-the-art BERT AI to provide accurate sentiment analysis with confidence scores. Perfect for product research, market analysis, and customer feedback insights!