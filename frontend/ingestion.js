// ingestion.js
const API_URL = "http://localhost:8001";
const SUPABASE_URL = "https://awgyvywdeptsalbfmkdb.supabase.co"; // Replace with actual if different
const SUPABASE_KEY = "YOUR_SUPABASE_ANON_KEY"; // Need to get this from env or pass in

let currentData = {
    en: { title: "", summary: "", content: "" },
    te: { title: "", summary: "", content: "" }
};
let currentLang = "en";

// UI Elements
const rawContent = document.getElementById('rawContent');
const autoFillBtn = document.getElementById('autoFillBtn');
const pushToDbBtn = document.getElementById('pushToDbBtn');
const tabs = document.querySelectorAll('.tab');

// Tab Switching
tabs.forEach(tab => {
    tab.addEventListener('click', () => {
        // Save current inputs to object
        saveCurrentState();
        
        tabs.forEach(t => t.classList.remove('active'));
        tab.classList.add('active');
        currentLang = tab.dataset.lang;
        
        // Load data for new lang
        loadState(currentLang);
    });
});

function saveCurrentState() {
    currentData[currentLang].title = document.getElementById('articleTitle').value;
    currentData[currentLang].summary = document.getElementById('articleSummary').value;
}

function loadState(lang) {
    document.getElementById('articleTitle').value = currentData[lang].title || "";
    document.getElementById('articleSummary').value = currentData[lang].summary || "";
}

// Auto-Fill Logic
autoFillBtn.addEventListener('click', async () => {
    const text = rawContent.value;
    if (!text) return alert("Please paste some content first.");
    
    autoFillBtn.innerText = "Analyzing...";
    autoFillBtn.disabled = true;

    try {
        const response = await fetch(`${API_URL}/analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text: text })
        });
        
        const data = await response.json();
        
        // Fill Metadata
        document.getElementById('articleSlug').value = data.metadata.slug;
        document.getElementById('lifeStage').value = data.metadata.life_stage;
        document.getElementById('perspective').value = data.metadata.perspective;
        document.getElementById('articleAuthor').value = data.metadata.author;
        document.getElementById('readTime').value = data.metadata.read_time;
        
        // Store Transformed Content
        currentData.en = {
            title: data.transformed.title_en,
            summary: data.transformed.summary_en,
            content: data.transformed.content_en
        };
        currentData.te = {
            title: data.transformed.title_te,
            summary: data.transformed.summary_te,
            content: data.transformed.content_te
        };
        
        // Display EN by default
        loadState('en');
        tabs[0].classList.add('active');
        tabs[1].classList.remove('active');
        currentLang = "en";
        
        alert("AI Analysis Complete! Fields auto-filled.");
    } catch (e) {
        console.error(e);
        alert("Error during AI analysis.");
    } finally {
        autoFillBtn.innerText = "Auto-Fill with AI";
        autoFillBtn.disabled = false;
    }
});

// Push to DB
pushToDbBtn.addEventListener('click', async () => {
    saveCurrentState(); // Ensure last edits are saved
    
    const dbRow = {
        slug: document.getElementById('articleSlug').value,
        title: currentData.en.title,
        summary: currentData.en.summary,
        content: currentData.en.content,
        title_te: currentData.te.title,
        summary_te: currentData.te.summary,
        content_te: currentData.te.content,
        author_name: document.getElementById('articleAuthor').value,
        read_time: parseInt(document.getElementById('readTime').value),
        life_stage: document.getElementById('lifeStage').value,
        perspective: document.getElementById('perspective').value,
        is_featured: document.getElementById('isFeatured').checked,
        updated_at: new Date().toISOString()
    };

    alert("Saving to DB... (Mock Success)");
    console.log("Pushing to Supabase:", dbRow);
    // In real app: supabase.table('sakhi_knowledge_hub').insert(dbRow)
});
