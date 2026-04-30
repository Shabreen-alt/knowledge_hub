import re
import hashlib
from urllib.parse import urlparse, urlunparse, parse_qsl, urlencode

def clean_url(url):
    """
    Removes tracking parameters (utm_*, etc.) from a URL to prevent duplicates.
    """
    if not url:
        return ""
    
    parsed = urlparse(url)
    # Remove common tracking parameters
    qsl = parse_qsl(parsed.query)
    clean_qsl = [(k, v) for k, v in qsl if not k.startswith('utm_') and k not in ['ref', 'source', 'fbclid']]
    
    # Reconstruct URL without tracking params
    new_query = urlencode(clean_qsl)
    clean_url = urlunparse((
        parsed.scheme,
        parsed.netloc,
        parsed.path,
        parsed.params,
        new_query,
        parsed.fragment
    ))
    return clean_url

def generate_content_hash(title, description=""):
    """
    Generates a unique hash based on title and description to catch duplicates
    even if the URL is different.
    """
    content = f"{title.strip().lower()}|{description.strip().lower()[:100]}"
    return hashlib.md5(content.encode('utf-8')).hexdigest()

def is_smart_match(title, description):
    """
    Advanced filtering logic:
    - High Priority words (always pass)
    - Medium Priority (require 2 matches or specific context)
    - Blacklist (always fail)
    """
    text = (str(title) + " " + str(description)).lower()
    
    blacklist = [
        'politics', 'economy', 'stock market', 'sports', 'football', 'celebrity', 'movie', 'war', 'election',
        'shopping', 'store', 'deal', 'coupon', 'discount', 'price', 'buy', 'cart', 'checkout', 'sale',
        'fashion', 'outfit', 'style', 'gossip', 'news-room', 'press-release'
    ]
    if any(word in text for word in blacklist):
        return False

    high_priority = [
        'pregnancy', 'pregnant', 'ivf', 'fertility', 'maternal', 'newborn', 'postpartum', 'breastfeeding', 
        'childbirth', 'ovulation', 'conception', 'parenting', 'pediatric', 'obstetric', 'gynecology',
        'prenatal', 'antenatal', 'baby health', 'infant care', 'labor', 'delivery'
    ]
    if any(word in text for word in high_priority):
        return True
        
    medium_priority = [
        'women', 'health', 'baby', 'child', 'doctor', 'clinic', 'medical', 'nutrition', 'diet', 'exercise', 
        'mental health', 'emotional', 'vaccination', 'ultrasound', 'screening'
    ]
    # If it's a medium priority word, require at least two or a high-priority match
    matches = [word for word in medium_priority if word in text]
    if len(matches) >= 2:
        return True
        
    return False

def is_high_quality(title, description):
    """
    Checks if the article content is substantial and not a 'broken' or 'not found' page.
    """
    t = str(title or "").lower()
    d = str(description or "").lower()
    
    # 1. Check for error indicators
    error_terms = ['404', 'not found', 'error 500', 'page not found', 'access denied', 'forbidden']
    if any(term in t for term in error_terms):
        return False
        
    # 2. Check for minimum length (avoid placeholders)
    if len(t) < 10: return False # Title too short
    if len(d) < 100: return False # Description/Summary too short
    
    # 3. Check for generic placeholder text
    placeholders = ['lorem ipsum', 'coming soon', 'under construction']
    if any(p in d for p in placeholders):
        return False
        
    return True
