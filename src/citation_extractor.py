import re
from bs4 import BeautifulSoup
import logging

# Configure logging
logger = logging.getLogger("CitationExtractor")

class CitationExtractor:
    def __init__(self, supabase_client):
        self.supabase = supabase_client
        # Patterns for medical references
        self.patterns = {
            "doi": r"10\.\d{4,9}/[-._;()/:A-Z0-9]+",
            "pubmed": r"PMID:\s?(\d+)",
            "pmc": r"PMCID:\s?PMC(\d+)",
            "link": r"https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+"
        }

    def extract_from_html(self, html_content):
        """Extracts structured citations from article HTML."""
        citations = []
        if not html_content:
            return citations

        soup = BeautifulSoup(html_content, 'html.parser')
        
        # 1. Extract <a> tags (Outbound Links)
        for a in soup.find_all('a', href=True):
            href = a['href']
            text = a.get_text(strip=True)
            
            # Skip internal/junk links
            if any(x in href for x in ["facebook.com", "twitter.com", "instagram.com", "login", "signup"]):
                continue
                
            citations.append({
                "source_url": href,
                "citation_text": text if text else "External Reference",
                "source_type": self._categorize_url(href)
            })

        # 2. Regex Search for DOI/PMID in text
        text_content = soup.get_text()
        for ctype, pattern in self.patterns.items():
            if ctype == "link": continue # Already handled by soup
            matches = re.finditer(pattern, text_content, re.IGNORECASE)
            for match in matches:
                citations.append({
                    "source_url": f"https://doi.org/{match.group(0)}" if ctype == "doi" else f"https://pubmed.ncbi.nlm.nih.gov/{match.group(1)}/",
                    "citation_text": match.group(0),
                    "source_type": ctype
                })

        return citations

    def _categorize_url(self, url):
        """Categorizes a URL into a source type."""
        domain = url.lower()
        if ".gov" in domain or "who.int" in domain: return "gov"
        if ".edu" in domain: return "edu"
        if ".org" in domain: return "org"
        if "pubmed" in domain or "ncbi.nlm.nih.gov" in domain: return "pubmed"
        if "doi.org" in domain: return "doi"
        return "commercial"

    # def save_citations(self, article_id, citations):
    #     """Saves extracted citations to the article_sources table."""
    #     if not citations:
    #         return

    #     for cit in citations:
    #         try:
    #             db_row = {
    #                 "article_id": article_id,
    #                 "source_url": cit["source_url"],
    #                 "citation_text": cit["citation_text"],
    #                 "source_type": cit["source_type"]
    #             }
    #             # Insert citation (ignoring duplicates if primary key handles it, or just plain insert)
    #             self.supabase.table('article_sources').upsert(
    #                 db_row
    #             ).execute()
    #         except Exception as e:
    #             logger.error(f"Error saving citation for article {article_id}: {e}")

    def save_citations(self, article_id, citations):
    """Saves extracted citations to the article_sources table."""
    if not citations:
        return

    # Optional: deduplicate inside Python before DB call
    seen_urls = set()

    for cit in citations:
        try:
            url = cit["source_url"]

            # Skip junk / empty URLs
            if not url or url == "/":
                continue

            # Avoid duplicate calls in same batch
            if url in seen_urls:
                continue
            seen_urls.add(url)

            db_row = {
                "article_id": article_id,
                "source_url": url,
                "citation_text": cit["citation_text"],
                "source_type": cit["source_type"]
            }

            self.supabase.table('article_sources').upsert(
                db_row,
                on_conflict="source_url"   # 🔥 THIS IS THE KEY FIX
            ).execute()

        except Exception as e:
            logger.error(f"Error saving citation for article {article_id}: {e}")

if __name__ == "__main__":
    # Test logic
    sample_html = """
    <p>According to the <a href="https://www.cdc.gov/pregnancy">CDC</a>, pregnancy is important. 
    See DOI: 10.1001/jama.2023.123 for more details. PMID: 12345678</p>
    """
    extractor = CitationExtractor(None)
    found = extractor.extract_from_html(sample_html)
    for f in found:
        print(f)
