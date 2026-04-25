// Global variables
let currentAnalysisData = null;
let sentimentChart = null;
let keywordsChart = null;

// DOM elements
const productInput = document.getElementById('productInput');
const analyzeBtn = document.getElementById('analyzeBtn');
const maxReviews = document.getElementById('maxReviews');
const useCache = document.getElementById('useCache');
const progressSection = document.getElementById('progressSection');
const progressBar = document.getElementById('progressBar');
const progressText = document.getElementById('progressText');
const resultsSection = document.getElementById('resultsSection');
const errorSection = document.getElementById('errorSection');
const errorMessage = document.getElementById('errorMessage');

// Initialize the application
document.addEventListener('DOMContentLoaded', function() {
    setupEventListeners();
    checkAPIHealth();
});

function setupEventListeners() {
    // Analyze button
    analyzeBtn.addEventListener('click', analyzeProduct);
    
    // Enter key in input
    productInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            analyzeProduct();
        }
    });
    
    // Cache stats button
    document.getElementById('cacheStatsBtn').addEventListener('click', showCacheStats);
    
    // Model info button
    document.getElementById('modelInfoBtn').addEventListener('click', showModelInfo);
    
    // Export buttons
    document.getElementById('exportJsonBtn').addEventListener('click', exportResults);
    document.getElementById('clearCacheBtn').addEventListener('click', clearCache);
    
    // Modal close buttons
    document.getElementById('closeCacheModal').addEventListener('click', () => {
        document.getElementById('cacheModal').classList.add('hidden');
    });
    
    document.getElementById('closeModelModal').addEventListener('click', () => {
        document.getElementById('modelModal').classList.add('hidden');
    });
}

async function checkAPIHealth() {
    try {
        const response = await fetch('/api/health');
        const data = await response.json();
        
        if (data.status === 'healthy') {
            console.log('API is healthy');
        } else {
            showError('API health check failed');
        }
    } catch (error) {
        console.error('Health check failed:', error);
        showError('Unable to connect to API');
    }
}

async function analyzeProduct() {
    const product = productInput.value.trim();
    
    if (!product) {
        showError('Please enter a product name or URL');
        return;
    }
    
    // Reset UI
    hideError();
    hideResults();
    showProgress();
    
    // Disable analyze button
    analyzeBtn.disabled = true;
    analyzeBtn.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i>Analyzing...';
    
    try {
        // Simulate progress updates
        updateProgress(10, 'Initializing analysis...');
        
        const requestData = {
            product_input: product,
            max_reviews: parseInt(maxReviews.value),
            use_cache: useCache.checked
        };
        
        updateProgress(20, 'Sending request to server...');
        
        const response = await fetch('/api/analyze', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(requestData)
        });
        
        updateProgress(40, 'Processing reviews...');
        
        const result = await response.json();
        
        if (result.success) {
            updateProgress(80, 'Generating insights...');
            
            currentAnalysisData = result.data;
            
            updateProgress(100, 'Analysis complete!');
            
            setTimeout(() => {
                hideProgress();
                displayResults(result.data, result.cached);
            }, 1000);
            
        } else {
            throw new Error(result.error || 'Analysis failed');
        }
        
    } catch (error) {
        console.error('Analysis error:', error);
        hideProgress();
        showError(`Analysis failed: ${error.message}`);
    } finally {
        // Re-enable analyze button
        analyzeBtn.disabled = false;
        analyzeBtn.innerHTML = '<i class="fas fa-play mr-2"></i>Analyze';
    }
}

function updateProgress(percentage, text) {
    progressBar.style.width = `${percentage}%`;
    progressText.textContent = text;
}

function showProgress() {
    progressSection.classList.remove('hidden');
    updateProgress(0, 'Starting analysis...');
}

function hideProgress() {
    progressSection.classList.add('hidden');
}

function displayResults(data, cached = false) {
    // Update overview cards
    document.getElementById('overallScore').textContent = data.overall_score.toFixed(1);
    document.getElementById('totalReviews').textContent = data.total_reviews;
    document.getElementById('positivePercent').textContent = `${data.sentiment_distribution.positive.toFixed(1)}%`;
    document.getElementById('negativePercent').textContent = `${data.sentiment_distribution.negative.toFixed(1)}%`;
    
    // Create sentiment chart
    createSentimentChart(data.sentiment_distribution);
    
    // Create keywords chart
    createKeywordsChart(data.top_keywords);
    
    // Display pros and cons
    displayProsAndCons(data.pros, data.cons);
    
    // Show cached indicator
    if (cached) {
        const cachedIndicator = document.createElement('div');
        cachedIndicator.className = 'bg-blue-100 border border-blue-400 text-blue-700 px-4 py-3 rounded-lg mb-4';
        cachedIndicator.innerHTML = '<i class="fas fa-info-circle mr-2"></i>Results loaded from cache';
        resultsSection.insertBefore(cachedIndicator, resultsSection.firstChild);
    }
    
    // Show results section
    resultsSection.classList.remove('hidden');
}

function createSentimentChart(sentimentData) {
    const ctx = document.getElementById('sentimentChart').getContext('2d');
    
    // Destroy existing chart if it exists
    if (sentimentChart) {
        sentimentChart.destroy();
    }
    
    sentimentChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Positive', 'Neutral', 'Negative'],
            datasets: [{
                data: [
                    sentimentData.positive,
                    sentimentData.neutral,
                    sentimentData.negative
                ],
                backgroundColor: [
                    '#10B981', // Green
                    '#F59E0B', // Yellow
                    '#EF4444'  // Red
                ],
                borderWidth: 2,
                borderColor: '#ffffff'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        padding: 20,
                        usePointStyle: true
                    }
                }
            }
        }
    });
}

function createKeywordsChart(keywordsData) {
    const ctx = document.getElementById('keywordsChart').getContext('2d');
    
    // Destroy existing chart if it exists
    if (keywordsChart) {
        keywordsChart.destroy();
    }
    
    // Prepare data
    const keywords = Object.keys(keywordsData).slice(0, 8); // Top 8 keywords
    const frequencies = keywords.map(keyword => keywordsData[keyword]);
    
    keywordsChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: keywords,
            datasets: [{
                label: 'Frequency',
                data: frequencies,
                backgroundColor: '#3B82F6',
                borderColor: '#1D4ED8',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        stepSize: 1
                    }
                },
                x: {
                    ticks: {
                        maxRotation: 45
                    }
                }
            }
        }
    });
}

function displayProsAndCons(pros, cons) {
    const prosList = document.getElementById('prosList');
    const consList = document.getElementById('consList');
    
    // Clear existing content
    prosList.innerHTML = '';
    consList.innerHTML = '';
    
    // Display pros
    if (pros && pros.length > 0) {
        pros.forEach(pro => {
            const li = document.createElement('li');
            li.className = 'flex items-center text-green-700';
            li.innerHTML = `<i class="fas fa-check-circle mr-2"></i>${pro}`;
            prosList.appendChild(li);
        });
    } else {
        prosList.innerHTML = '<li class="text-gray-500 italic">No specific pros identified</li>';
    }
    
    // Display cons
    if (cons && cons.length > 0) {
        cons.forEach(con => {
            const li = document.createElement('li');
            li.className = 'flex items-center text-red-700';
            li.innerHTML = `<i class="fas fa-times-circle mr-2"></i>${con}`;
            consList.appendChild(li);
        });
    } else {
        consList.innerHTML = '<li class="text-gray-500 italic">No specific cons identified</li>';
    }
}

async function showCacheStats() {
    try {
        const response = await fetch('/api/cache/stats');
        const result = await response.json();
        
        if (result.success) {
            const stats = result.data;
            const content = document.getElementById('cacheStatsContent');
            
            content.innerHTML = `
                <div class="space-y-3">
                    <div class="flex justify-between">
                        <span>Storage Type:</span>
                        <span class="font-semibold capitalize">${stats.storage_type}</span>
                    </div>
                    <div class="flex justify-between">
                        <span>Total Entries:</span>
                        <span class="font-semibold">${stats.total_entries}</span>
                    </div>
                    <div class="flex justify-between">
                        <span>Active Entries:</span>
                        <span class="font-semibold text-green-600">${stats.active_entries}</span>
                    </div>
                    <div class="flex justify-between">
                        <span>Expired Entries:</span>
                        <span class="font-semibold text-red-600">${stats.expired_entries}</span>
                    </div>
                </div>
            `;
            
            document.getElementById('cacheModal').classList.remove('hidden');
        } else {
            showError('Failed to load cache stats');
        }
    } catch (error) {
        showError('Error loading cache stats');
    }
}

async function showModelInfo() {
    try {
        const response = await fetch('/api/model/info');
        const result = await response.json();
        
        if (result.success) {
            const info = result.data;
            const content = document.getElementById('modelInfoContent');
            
            content.innerHTML = `
                <div class="space-y-3">
                    <div class="flex justify-between">
                        <span>Model Name:</span>
                        <span class="font-semibold text-sm">${info.model_name}</span>
                    </div>
                    <div class="flex justify-between">
                        <span>Device:</span>
                        <span class="font-semibold uppercase">${info.device}</span>
                    </div>
                    <div class="flex justify-between">
                        <span>Status:</span>
                        <span class="font-semibold ${info.is_loaded ? 'text-green-600' : 'text-red-600'}">
                            ${info.is_loaded ? 'Loaded' : 'Not Loaded'}
                        </span>
                    </div>
                </div>
            `;
            
            document.getElementById('modelModal').classList.remove('hidden');
        } else {
            showError('Failed to load model info');
        }
    } catch (error) {
        showError('Error loading model info');
    }
}

function exportResults() {
    if (!currentAnalysisData) {
        showError('No analysis data to export');
        return;
    }
    
    const dataStr = JSON.stringify(currentAnalysisData, null, 2);
    const dataBlob = new Blob([dataStr], {type: 'application/json'});
    
    const link = document.createElement('a');
    link.href = URL.createObjectURL(dataBlob);
    link.download = `review_analysis_${currentAnalysisData.product_name.replace(/\s+/g, '_')}.json`;
    link.click();
}

async function clearCache() {
    if (confirm('Are you sure you want to clear all cached results?')) {
        try {
            const response = await fetch('/api/cache/clear', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                }
            });
            
            const result = await response.json();
            
            if (result.success) {
                alert('Cache cleared successfully');
            } else {
                showError('Failed to clear cache');
            }
        } catch (error) {
            showError('Error clearing cache');
        }
    }
}

function showError(message) {
    errorMessage.textContent = message;
    errorSection.classList.remove('hidden');
    
    // Auto-hide after 5 seconds
    setTimeout(() => {
        hideError();
    }, 5000);
}

function hideError() {
    errorSection.classList.add('hidden');
}

function hideResults() {
    resultsSection.classList.add('hidden');
}