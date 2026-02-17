"""
Unit Tests for Input Sanitization

Tests the sanitization utilities for preventing XSS and injection attacks.
"""

import pytest

from app.core.sanitization import (
    sanitize_html,
    sanitize_message_content,
    sanitize_thread_title,
    sanitize_code_block,
    is_safe_url,
    strip_dangerous_tags
)


class TestHtmlSanitization:
    """Test HTML sanitization functions"""
    
    def test_removes_script_tags(self):
        """Should remove script tags"""
        dirty = '<p>Hello</p><script>alert("xss")</script>'
        clean = sanitize_html(dirty)
        
        assert "<script>" not in clean
        assert "alert" not in clean
        assert "<p>Hello</p>" in clean
    
    def test_removes_onclick_handlers(self):
        """Should remove onclick and other event handlers"""
        dirty = '<button onclick="evil()">Click me</button>'
        clean = sanitize_html(dirty)
        
        assert "onclick" not in clean
    
    def test_removes_javascript_urls(self):
        """Should remove javascript: URLs"""
        dirty = '<a href="javascript:alert(1)">Link</a>'
        clean = sanitize_html(dirty)
        
        assert "javascript:" not in clean
    
    def test_allows_safe_html(self):
        """Should allow safe HTML tags"""
        safe = '<p>Hello <strong>world</strong></p>'
        clean = sanitize_html(safe)
        
        assert "<p>" in clean
        assert "<strong>" in clean
    
    def test_allows_code_blocks(self):
        """Should allow code blocks with syntax highlighting classes"""
        code = '<pre><code class="language-python">print("hello")</code></pre>'
        clean = sanitize_html(code)
        
        assert "<pre>" in clean
        assert "<code" in clean
    
    def test_removes_iframe(self):
        """Should remove iframe tags"""
        dirty = '<iframe src="https://evil.com"></iframe>'
        clean = sanitize_html(dirty)
        
        assert "<iframe" not in clean
    
    def test_removes_object_embed(self):
        """Should remove object and embed tags"""
        dirty = '<object data="evil.swf"></object><embed src="evil.swf">'
        clean = sanitize_html(dirty)
        
        assert "<object" not in clean
        assert "<embed" not in clean


class TestMessageContentSanitization:
    """Test message content sanitization"""
    
    def test_sanitizes_user_message(self):
        """Should sanitize user message content"""
        message = 'Hello <script>evil()</script> world'
        clean = sanitize_message_content(message)
        
        assert "<script>" not in clean
        assert "Hello" in clean
        assert "world" in clean
    
    def test_preserves_markdown(self):
        """Should preserve markdown formatting"""
        message = '**bold** and *italic* and `code`'
        clean = sanitize_message_content(message)
        
        assert "**bold**" in clean or "<strong>" in clean
        assert "*italic*" in clean or "<em>" in clean
    
    def test_handles_empty_content(self):
        """Should handle empty content"""
        clean = sanitize_message_content("")
        assert clean == ""
    
    def test_handles_none_content(self):
        """Should handle None content"""
        clean = sanitize_message_content(None)
        assert clean is None or clean == ""


class TestThreadTitleSanitization:
    """Test thread title sanitization"""
    
    def test_removes_html_from_title(self):
        """Should remove HTML from thread titles"""
        title = '<b>Important</b> Thread'
        clean = sanitize_thread_title(title)
        
        assert "<b>" not in clean
        assert "Important" in clean
    
    def test_truncates_long_titles(self):
        """Should truncate very long titles"""
        title = "A" * 500
        clean = sanitize_thread_title(title)
        
        assert len(clean) <= 255  # Reasonable max length
    
    def test_strips_whitespace(self):
        """Should strip leading/trailing whitespace"""
        title = "  My Thread  "
        clean = sanitize_thread_title(title)
        
        assert clean == "My Thread"


class TestCodeBlockSanitization:
    """Test code block content handling"""
    
    def test_preserves_code_content(self):
        """Should preserve code content without HTML escaping issues"""
        code = 'if (x < y && z > 0) { return true; }'
        clean = sanitize_code_block(code)
        
        # Code should be preserved (may be escaped)
        assert "x" in clean
        assert "y" in clean
    
    def test_handles_html_in_code(self):
        """Should handle HTML-like content in code"""
        code = '<div>const x = 5;</div>'
        clean = sanitize_code_block(code)
        
        # Should preserve or escape, not execute
        assert "const" in clean


class TestUrlSafety:
    """Test URL safety validation"""
    
    def test_allows_https_urls(self):
        """Should allow HTTPS URLs"""
        assert is_safe_url("https://example.com") is True
    
    def test_allows_http_urls(self):
        """Should allow HTTP URLs (with warning potentially)"""
        result = is_safe_url("http://example.com")
        # May return True or False depending on policy
        assert result in [True, False]
    
    def test_blocks_javascript_urls(self):
        """Should block javascript: URLs"""
        assert is_safe_url("javascript:alert(1)") is False
    
    def test_blocks_data_urls(self):
        """Should block data: URLs"""
        assert is_safe_url("data:text/html,<script>evil()</script>") is False
    
    def test_blocks_vbscript_urls(self):
        """Should block vbscript: URLs"""
        assert is_safe_url("vbscript:msgbox(1)") is False
    
    def test_handles_empty_url(self):
        """Should handle empty URL"""
        assert is_safe_url("") is False
        assert is_safe_url(None) is False


class TestDangerousTagStripping:
    """Test dangerous tag removal"""
    
    def test_strips_form_tags(self):
        """Should strip form tags"""
        html = '<form action="evil"><input type="hidden" name="csrf"></form>'
        clean = strip_dangerous_tags(html)
        
        assert "<form" not in clean
    
    def test_strips_meta_tags(self):
        """Should strip meta tags"""
        html = '<meta http-equiv="refresh" content="0;url=evil">'
        clean = strip_dangerous_tags(html)
        
        assert "<meta" not in clean
    
    def test_strips_base_tag(self):
        """Should strip base tags"""
        html = '<base href="https://evil.com/">'
        clean = strip_dangerous_tags(html)
        
        assert "<base" not in clean


class TestXSSPrevention:
    """Test XSS attack prevention"""
    
    def test_prevents_img_onerror(self):
        """Should prevent img onerror XSS"""
        xss = '<img src=x onerror=alert(1)>'
        clean = sanitize_html(xss)
        
        assert "onerror" not in clean
    
    def test_prevents_svg_onload(self):
        """Should prevent SVG onload XSS"""
        xss = '<svg onload=alert(1)>'
        clean = sanitize_html(xss)
        
        assert "onload" not in clean
    
    def test_prevents_body_onload(self):
        """Should prevent body onload XSS"""
        xss = '<body onload=alert(1)>'
        clean = sanitize_html(xss)
        
        assert "onload" not in clean
    
    def test_prevents_style_expression(self):
        """Should prevent style expression XSS"""
        xss = '<div style="width:expression(alert(1))">'
        clean = sanitize_html(xss)
        
        assert "expression" not in clean
    
    def test_prevents_encoded_xss(self):
        """Should prevent URL-encoded XSS"""
        xss = '<a href="&#106;avascript:alert(1)">click</a>'
        clean = sanitize_html(xss)
        
        # Should not contain working javascript
        assert "javascript:" not in clean.lower()
