import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from model.bert_model import BERTSentimentAnalyzer
from utils.scraper import ReviewScraper
from utils.preprocessing import TextPreprocessor
from utils.aggregator import SentimentAggregator
from database.db import DatabaseManager
import time

# Page configuration
st.set_page_config(
    page_title="Product Review Analyzer",
    page_icon="📊",
    layout="wide"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def load_components():
    """Load and cache all components"""
    bert_analyzer = BERTSentimentAnalyzer()
    scraper = ReviewScraper()
    preprocessor = TextPreprocessor()
    aggregator = SentimentAggregator()
    db_manager = DatabaseManager()
    return bert_analyzer, scraper, preprocessor, aggregator, db_manager

def main():
    # Header
    st.markdown('<h1 class="main-header">🔍 Product Review Analyzer</h1>', unsafe_allow_html=True)
    st.markdown("**Analyze product sentiment using advanced BERT AI model**")
    
    # Load components
    bert_analyzer, scraper, preprocessor, aggregator, db_manager = load_components()
    
    # Sidebar
    st.sidebar.header("⚙️ Configuration")
    max_reviews = st.sidebar.slider("Maximum reviews to analyze", 10, 100, 50)
    use_cache = st.sidebar.checkbox("Use cached results", value=True)
    
    # Main input
    col1, col2 = st.columns([3, 1])
    
    with col1:
        product_input = st.text_input(
            "Enter product name or URL:",
            placeholder="e.g., iPhone 15 Pro or https://amazon.com/product-url"
        )
    
    with col2:
        st.write("")  # Spacing
        analyze_button = st.button("🚀 Analyze Reviews", type="primary")
    
    if analyze_button and product_input:
        # Check cache first
        if use_cache:
            cached_result = db_manager.get_cached_result(product_input)
            if cached_result:
                st.success("📋 Found cached results!")
                display_results(cached_result)
                return
        
        # Progress tracking
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        try:
            # Step 1: Scrape reviews
            status_text.text("🔍 Collecting reviews...")
            progress_bar.progress(20)
            
            reviews_data = scraper.scrape_reviews(product_input, max_reviews)
            
            if not reviews_data or len(reviews_data) == 0:
                st.warning("⚠️ No reviews found. Using sample data...")
                reviews_data = scraper.get_sample_data()
            
            st.info(f"📊 Found {len(reviews_data)} reviews")
            
            # Step 2: Preprocess text
            status_text.text("🧹 Preprocessing text...")
            progress_bar.progress(40)
            
            processed_reviews = []
            for review in reviews_data:
                processed_text = preprocessor.preprocess_text(review['text'])
                processed_reviews.append({
                    'original_text': review['text'],
                    'processed_text': processed_text,
                    'rating': review.get('rating', None)
                })
            
            # Step 3: Analyze sentiment
            status_text.text("🤖 Analyzing sentiment with BERT...")
            progress_bar.progress(60)
            
            sentiment_results = []
            for i, review in enumerate(processed_reviews):
                if i % 10 == 0:  # Update progress every 10 reviews
                    progress_bar.progress(60 + (i / len(processed_reviews)) * 30)
                
                sentiment = bert_analyzer.predict_sentiment(review['processed_text'])
                sentiment_results.append({
                    **review,
                    'sentiment': sentiment['label'],
                    'confidence': sentiment['confidence']
                })
            
            # Step 4: Aggregate results
            status_text.text("📈 Generating insights...")
            progress_bar.progress(90)
            
            analysis_result = aggregator.aggregate_sentiments(sentiment_results, product_input)
            
            # Step 5: Cache results
            if use_cache:
                db_manager.cache_result(product_input, analysis_result)
            
            progress_bar.progress(100)
            status_text.text("✅ Analysis complete!")
            time.sleep(1)
            
            # Clear progress indicators
            progress_bar.empty()
            status_text.empty()
            
            # Display results
            display_results(analysis_result)
            
        except Exception as e:
            st.error(f"❌ Error during analysis: {str(e)}")
            st.info("💡 Try with a different product name or check your internet connection")

def display_results(result):
    """Display analysis results"""
    
    # Overall metrics
    st.header("📊 Overall Sentiment Analysis")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Overall Score",
            f"{result['overall_score']:.1f}/5.0",
            delta=f"{result['overall_score'] - 3.0:.1f}"
        )
    
    with col2:
        st.metric(
            "Total Reviews",
            result['total_reviews']
        )
    
    with col3:
        st.metric(
            "Positive %",
            f"{result['sentiment_distribution']['positive']:.1f}%"
        )
    
    with col4:
        st.metric(
            "Negative %",
            f"{result['sentiment_distribution']['negative']:.1f}%"
        )
    
    # Visualizations
    col1, col2 = st.columns(2)
    
    with col1:
        # Sentiment distribution pie chart
        st.subheader("🥧 Sentiment Distribution")
        
        labels = ['Positive', 'Neutral', 'Negative']
        values = [
            result['sentiment_distribution']['positive'],
            result['sentiment_distribution']['neutral'],
            result['sentiment_distribution']['negative']
        ]
        colors = ['#2ecc71', '#f39c12', '#e74c3c']
        
        fig_pie = go.Figure(data=[go.Pie(
            labels=labels,
            values=values,
            marker_colors=colors,
            hole=0.3
        )])
        fig_pie.update_layout(height=400)
        st.plotly_chart(fig_pie, use_container_width=True)
    
    with col2:
        # Top keywords bar chart
        st.subheader("🔑 Top Keywords")
        
        if result['top_keywords']:
            keywords_df = pd.DataFrame(
                list(result['top_keywords'].items()),
                columns=['Keyword', 'Frequency']
            ).head(10)
            
            fig_bar = px.bar(
                keywords_df,
                x='Frequency',
                y='Keyword',
                orientation='h',
                color='Frequency',
                color_continuous_scale='viridis'
            )
            fig_bar.update_layout(height=400, yaxis={'categoryorder': 'total ascending'})
            st.plotly_chart(fig_bar, use_container_width=True)
    
    # Pros and Cons
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("✅ Pros")
        if result['pros']:
            for pro in result['pros'][:5]:
                st.write(f"• {pro}")
        else:
            st.write("No specific pros identified")
    
    with col2:
        st.subheader("❌ Cons")
        if result['cons']:
            for con in result['cons'][:5]:
                st.write(f"• {con}")
        else:
            st.write("No specific cons identified")
    
    # Download option
    st.header("💾 Export Results")
    
    # Create downloadable data
    export_data = {
        'product': result['product_name'],
        'analysis_date': result['timestamp'],
        'overall_score': result['overall_score'],
        'total_reviews': result['total_reviews'],
        'sentiment_distribution': result['sentiment_distribution'],
        'top_keywords': result['top_keywords'],
        'pros': result['pros'],
        'cons': result['cons']
    }
    
    st.download_button(
        label="📥 Download Analysis Report (JSON)",
        data=pd.Series(export_data).to_json(indent=2),
        file_name=f"review_analysis_{result['product_name'].replace(' ', '_')}.json",
        mime="application/json"
    )

if __name__ == "__main__":
    main()