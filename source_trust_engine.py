import urllib.parse
import logging

# Configure logging
logger = logging.getLogger("SourceTrustEngine")

class SourceTrustEngine:
    def __init__(self):
        # Whitelist of high-trust medical domains
        self.whitelist = {
            "who.int": 100,      # World Health Organization
            "cdc.gov": 100,      # CDC
            "nih.gov": 100,      # NIH
            "nhs.uk": 100,       # NHS UK
            "mayoclinic.org": 95,
            "clevelandclinic.org": 95,
            "webmd.com": 85,
            "healthline.com": 80,
            "babycenter.com": 80,
            "medlineplus.gov": 100,
            "hopkinsmedicine.org": 95
        }
        
    def evaluate_source(self, url):
        """
        Scores a source URL based on domain type and whitelist presence.
        Returns: {trust_score, evidence_level, reason}
        """
        if not url:
            return {"trust_score": 0, "evidence_level": "C", "reason": "No URL provided"}

        parsed = urllib.parse.urlparse(url)
        domain = parsed.netloc.lower().replace("www.", "")
        path = parsed.path.lower()
        
        score = 50 # Base score for commercial sites
        reason = "Standard commercial health source"
        
        # 1. Check Whitelist
        if domain in self.whitelist:
            score = self.whitelist[domain]
            reason = f"Verified high-trust domain: {domain}"
        
        # 2. Domain TLD Boost
        elif domain.endswith(".gov"):
            score = 95
            reason = "Government health authority"
        elif domain.endswith(".edu"):
            score = 90
            reason = "Academic/Research institution"
        elif domain.endswith(".org"):
            score = 85
            reason = "Non-profit health organization"
            
        # 3. Security Check
        if parsed.scheme != "https":
            score -= 20
            reason += " (WARNING: Unsecured Connection)"
            
        # 4. Evidence Level Mapping
        evidence_level = "C"
        if score >= 90:
            evidence_level = "A" # Meta-analyses, Govt Guidelines
        elif score >= 75:
            evidence_level = "B" # Peer-reviewed, Trusted Portals
            
        return {
            "trust_score": score,
            "evidence_level": evidence_level,
            "credibility_reason": reason,
            "primary_source_domain": domain
        }

    def analyze_content_credibility(self, html_content):
        """Analyzes HTML for citation density and author credentials."""
        # Simple heuristic: Look for 'References', 'Sources', 'Citations', 'M.D.', 'Ph.D.'
        citation_count = 0
        has_author_credentials = False
        
        content_lower = str(html_content).lower()
        
        # Count potential reference markers
        markers = ["ref-", "source-", "citation", "references", "http"]
        for marker in markers:
            citation_count += content_lower.count(marker)
            
        # Check for MD/PhD signatures
        if " m.d." in content_lower or " md " in content_lower or "ph.d." in content_lower or " phd " in content_lower:
            has_author_credentials = True
            
        return {
            "citation_count": min(citation_count, 20), # Cap at 20
            "has_author_credentials": has_author_credentials
        }

if __name__ == "__main__":
    engine = SourceTrustEngine()
    test_urls = [
        "https://www.cdc.gov/pregnancy/index.html",
        "http://untrusted-blog.com/tips",
        "https://mayoclinic.org/symptoms"
    ]
    for url in test_urls:
        print(f"URL: {url} -> {engine.evaluate_source(url)}")
