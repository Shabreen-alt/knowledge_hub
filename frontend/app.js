// Supabase Configuration
const SUPABASE_URL = 'https://awgyvywdeptsalbfmkdb.supabase.co';
const SUPABASE_KEY = 'sb_publishable_Rry78qho7P1dU4cteqeO0g_YIkFv6nQ';

// Initialize Supabase Client
const { createClient } = window.supabase;
const db = createClient(SUPABASE_URL, SUPABASE_KEY);

// State Management
let articles = [];
let currentPage = 0;
const pageSize = 12;
let currentSearch = '';
let currentSource = 'all';
let currentLang = 'en'; // Default language
let hasMore = true;

// DOM Elements
const articleGrid = document.getElementById('articleGrid');
const searchInput = document.getElementById('articleSearch');
const sourceFilter = document.getElementById('sourceFilter');
const loadMoreBtn = document.getElementById('loadMoreBtn');
const loadMoreContainer = document.getElementById('loadMoreContainer');
const emptyState = document.getElementById('emptyState');
const errorState = document.getElementById('errorState');
const errorMessage = document.getElementById('errorMessage');
const languageSwitcher = document.getElementById('languageSwitcher');
const articleModal = document.getElementById('articleModal');
const closeModal = document.getElementById('closeModal');

// Initialize
async function init() {
    setupEventListeners();
    await fetchArticles(true);
}

// Event Listeners
function setupEventListeners() {
    // Language Switcher
    languageSwitcher.addEventListener('click', (e) => {
        const btn = e.target.closest('.lang-btn');
        if (!btn) return;
        
        document.querySelectorAll('.lang-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        currentLang = btn.dataset.lang;
        
        // Re-render the existing articles list with the new language
        articleGrid.innerHTML = '';
        renderArticles(articles);
    });

    // Real-time search with debounce
    let debounceTimer;
    searchInput.addEventListener('input', (e) => {
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(() => {
            currentSearch = e.target.value.trim();
            fetchArticles(true);
        }, 300);
    });

    // Source filter
    sourceFilter.addEventListener('change', (e) => {
        currentSource = e.target.value;
        fetchArticles(true);
    });

    // Load more
    loadMoreBtn.addEventListener('click', () => {
        fetchArticles(false);
    });

    // Close Modal
    if (closeModal) {
        closeModal.addEventListener('click', () => {
            articleModal.classList.remove('active');
            document.body.style.overflow = 'auto';
        });
    }

    // Close modal on outside click
    window.addEventListener('click', (e) => {
        if (e.target === articleModal) {
            articleModal.classList.remove('active');
            document.body.style.overflow = 'auto';
        }
    });
}

// Fetch articles from Supabase
async function fetchArticles(reset = false) {
    if (reset) {
        currentPage = 0;
        articles = [];
        articleGrid.innerHTML = '';
        showLoadingSkeletons();
        hasMore = true;
    }

    if (!hasMore && !reset) return;

    try {
        hideStates();
        loadMoreBtn.disabled = true;
        loadMoreBtn.textContent = 'Loading...';

        // NOTE: We now use 'sakhi_knowledge_hub' table as it has the content_te and summary_te columns!
        let query = db
            .from('sakhi_knowledge_hub')
            .select('id, title, summary, content, title_te, summary_te, content_te, url, published_at', { count: 'exact' })
            .order('published_at', { ascending: false });

        // Apply Search
        if (currentSearch) {
            query = query.ilike('title', `%${currentSearch}%`);
        }

        // Apply Topic Filter (Source in this table is not explicit, we use keywords in title/summary)
        if (currentSource !== 'all') {
            query = query.or(`title.ilike.%${currentSource}%,summary.ilike.%${currentSource}%`);
        }

        // Pagination
        const from = currentPage * pageSize;
        const to = from + pageSize - 1;
        query = query.range(from, to);

        const { data, error, count } = await query;

        if (error) throw error;

        articles = reset ? data : [...articles, ...data];
        hasMore = articles.length < count;
        currentPage++;

        if (reset) articleGrid.innerHTML = '';
        renderArticles(data);
        
        updateUIState(articles.length, count);

    } catch (err) {
        console.error('Fetch Error:', err);
        showError(err.message);
    } finally {
        loadMoreBtn.disabled = false;
        loadMoreBtn.textContent = 'Load More Articles';
    }
}

// Render Article Cards
function renderArticles(newArticles) {
    // Remove skeletons if present
    const skeletons = articleGrid.querySelectorAll('.skeleton-card');
    skeletons.forEach(s => s.remove());

    newArticles.forEach(article => {
        const date = article.published_at 
            ? new Date(article.published_at).toLocaleDateString(currentLang === 'te' ? 'te-IN' : 'en-US', { month: 'short', day: 'numeric', year: 'numeric' })
            : (currentLang === 'te' ? 'ఇప్పుడే ప్రచురించబడింది' : 'Recently Published');

        const displayTitle = currentLang === 'te' && article.title_te ? article.title_te : article.title;
        const displayDesc = currentLang === 'te' && article.summary_te ? article.summary_te : (article.summary || '');
        
        // Extract source from URL
        let displaySource = 'Medical Insight';
        try {
            if (article.url) {
                displaySource = new URL(article.url).hostname.replace('www.', '');
            }
        } catch (e) {}

        const card = document.createElement('div');
        card.className = 'article-card';
        
        card.innerHTML = `
            <div class="card-header">
                <span class="source-badge">${displaySource}</span>
                <span class="read-time">4 min read</span>
            </div>
            <h3 class="article-title">${displayTitle}</h3>
            <p class="article-desc">${displayDesc}</p>
            <div class="article-footer">
                <span class="publish-date">${date}</span>
                <button class="read-more-btn">
                    ${currentLang === 'te' ? 'పూర్తిగా చదవండి' : 'Read Full Article'}
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
                </button>
            </div>
        `;

        // Handle Click
        card.addEventListener('click', (e) => {
            // Check if user clicked the button specifically or the card
            openArticleModal(article);
        });

        // Add explicit button listener just in case
        const btn = card.querySelector('.read-more-btn');
        btn.addEventListener('click', (e) => {
            e.stopPropagation(); // Prevent double trigger
            openArticleModal(article);
        });
        
        articleGrid.appendChild(card);
    });
}

// Open Modal with Article Details
function openArticleModal(article) {
    const articleModal = document.getElementById('articleModal');
    const modalBody = document.getElementById('modalBody');

    const displayTitle = currentLang === 'te' && article.title_te ? article.title_te : article.title;
    const displayContent = currentLang === 'te' && article.content_te ? article.content_te : (article.content || article.summary);
    const displayDesc = currentLang === 'te' && article.summary_te ? article.summary_te : (article.summary || '');
    
    // Simple markdown-to-html conversion for the body
    let htmlContent = displayContent
        .replace(/\n/g, '<br>')
        .replace(/### (.*)/g, '<h3>$1</h3>')
        .replace(/\*\*(.*)\*\*/g, '<strong>$1</strong>');
        
    // Add "Back to Knowledge Hub" button look
    modalBody.innerHTML = `
        <button class="back-btn" id="modalBackBtn">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
            ${currentLang === 'te' ? 'తిరిగి నాలెడ్జ్ హబ్‌కి' : 'Back to Knowledge Hub'}
        </button>
        <div class="article-content-wrapper">
            <div class="article-tag">GUIDE</div>
            <h1 class="article-main-title">${displayTitle}</h1>
            <p class="article-summary">${displayDesc}</p>
            
            <div class="reviewer-card">
                <div class="expert-avatar">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>
                </div>
                <div class="expert-info">
                    <span class="expert-name">${currentLang === 'te' ? 'వైద్య నిపుణుడిచే సమీక్షించబడింది' : 'Reviewed by Medical Expert'}</span>
                    <div class="expert-meta">
                        <span class="verified-icon">
                            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>
                            ${currentLang === 'te' ? 'వైద్యపరంగా ధృవీకరించబడింది' : 'Medically Reviewed'}
                        </span>
                        <span>• ${currentLang === 'te' ? '4 నిమిషాల చదువు' : '4 min read'}</span>
                    </div>
                </div>
            </div>

            <div class="main-content-text">${htmlContent}</div>
        </div>
    `;

    // Hook up the back button inside modal
    document.getElementById('modalBackBtn').addEventListener('click', (e) => {
        e.stopPropagation();
        articleModal.classList.remove('active');
        document.body.style.overflow = 'auto';
    });

    articleModal.classList.add('active');
    document.querySelector('.modal-content').scrollTop = 0; // Scroll to top
    document.body.style.overflow = 'hidden';
}

// UI State Helpers
function showLoadingSkeletons() {
    for (let i = 0; i < 6; i++) {
        const skeleton = document.createElement('div');
        skeleton.className = 'article-card skeleton-card';
        skeleton.innerHTML = `
            <div class="skeleton" style="height: 12px; width: 60px; margin-bottom: 12px;"></div>
            <div class="skeleton" style="height: 24px; width: 100%; margin-bottom: 12px;"></div>
            <div class="skeleton" style="height: 60px; width: 100%; margin-bottom: 20px;"></div>
            <div class="article-footer">
                <div class="skeleton" style="height: 12px; width: 80px;"></div>
                <div class="skeleton" style="height: 12px; width: 60px;"></div>
            </div>
        `;
        articleGrid.appendChild(skeleton);
    }
}

function updateUIState(currentCount, totalCount) {
    if (currentCount === 0) {
        emptyState.style.display = 'block';
        loadMoreContainer.style.display = 'none';
    } else {
        emptyState.style.display = 'none';
        loadMoreContainer.style.display = hasMore ? 'flex' : 'none';
    }
}

function showError(msg) {
    errorState.style.display = 'block';
    errorMessage.textContent = msg;
    articleGrid.innerHTML = '';
}

function hideStates() {
    errorState.style.display = 'none';
    emptyState.style.display = 'none';
}

// Start the app
init();
