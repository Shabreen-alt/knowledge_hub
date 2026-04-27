import os
import pytest
from unittest.mock import patch, MagicMock
from rss_processor import clean_html, process_rss_feeds

def test_clean_html():
    """Test that HTML tags are properly stripped from strings."""
    assert clean_html("<p>This is a <b>test</b>.</p>") == "This is a test."
    assert clean_html("No html here") == "No html here"
    assert clean_html("") == ""
    assert clean_html(None) == ""

@patch("rss_processor.load_dotenv")
@patch("rss_processor.create_client")
@patch("rss_processor.feedparser.parse")
@patch.dict(os.environ, {
    "SUPABASE_URL": "http://mock-url.com",
    "SUPABASE_SERVICE_ROLE_KEY": "mock-key",
    "RSS_FEEDS": "http://mock-feed.com/rss"
})
def test_process_rss_feeds_filters_by_keyword(mock_parse, mock_create_client, mock_load_dotenv):
    """Test that articles are correctly filtered by healthcare keywords."""
    
    # Mock Supabase Client
    mock_supabase = MagicMock()
    mock_create_client.return_value = mock_supabase
    
    # Mock Feedparser response
    mock_feed = MagicMock()
    mock_feed.bozo = False
    mock_feed.feed = {"title": "Mock Source"}
    
    # Entry 1: Contains keyword "pregnancy" (Should be inserted)
    entry1 = {
        "title": "Healthy Pregnancy Tips",
        "link": "https://www.who.int/pregnancy-tips",
        "description": "Tips for a safe pregnancy."
    }
    
    # Entry 2: Irrelevant topic (Should be skipped)
    entry2 = {
        "title": "New Tech Gadgets 2026",
        "link": "https://www.tech.com/news",
        "description": "The latest smartphones and laptops."
    }
    
    # Entry 3: Contains keyword "ivf" in description only (Should be inserted)
    entry3 = {
        "title": "Medical Advances",
        "link": "https://www.medical.com/advances",
        "description": "New studies on IVF success rates."
    }
    
    mock_feed.entries = [entry1, entry2, entry3]
    mock_parse.return_value = mock_feed
    
    # Run processor
    stats = process_rss_feeds()
    
    # Assertions
    assert stats["inserted"] == 2
    assert stats["skipped"] == 0
    assert stats["errors"] == 0
    
    # Ensure insert was called exactly 2 times
    assert mock_supabase.table().insert.call_count == 2
    
    # Check what was actually inserted to verify domain extraction
    inserted_data_1 = mock_supabase.table().insert.call_args_list[0][0][0]
    assert inserted_data_1["title"] == "Healthy Pregnancy Tips"
    assert inserted_data_1["source"] == "who.int"  # Extracted from URL
    
    inserted_data_2 = mock_supabase.table().insert.call_args_list[1][0][0]
    assert inserted_data_2["title"] == "Medical Advances"
    assert inserted_data_2["source"] == "medical.com"  # Extracted from URL

@patch("rss_processor.load_dotenv")
@patch("rss_processor.create_client")
@patch("rss_processor.feedparser.parse")
@patch.dict(os.environ, {
    "SUPABASE_URL": "http://mock-url.com",
    "SUPABASE_SERVICE_ROLE_KEY": "mock-key",
    "RSS_FEEDS": "http://mock-feed.com/rss"
})
def test_process_rss_feeds_duplicate_handling(mock_parse, mock_create_client, mock_load_dotenv):
    """Test that duplicate key errors from the database are handled gracefully."""
    
    mock_supabase = MagicMock()
    mock_create_client.return_value = mock_supabase
    
    mock_feed = MagicMock()
    mock_feed.bozo = False
    mock_feed.feed = {"title": "Mock Source"}
    
    # Entry matching keyword
    entry = {
        "title": "Baby Health",
        "link": "https://www.example.com",
        "description": "Baby care tips."
    }
    mock_feed.entries = [entry]
    mock_parse.return_value = mock_feed
    
    # Force the insert to raise an exception simulating a unique constraint violation
    mock_supabase.table().insert().execute.side_effect = Exception("duplicate key value violates unique constraint")
    
    stats = process_rss_feeds()
    
    assert stats["inserted"] == 0
    assert stats["skipped"] == 1
    assert stats["errors"] == 0
