"""
Input Sanitization - Prevents XSS, injection attacks, and validates input.
"""
import re
import html
from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, validator, field_validator
import bleach
from bleach.css_sanitizer import CSSSanitizer
import logging

logger = logging.getLogger(__name__)


# Allowed HTML tags for markdown content
ALLOWED_TAGS = [
    'p', 'br', 'hr',
    'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'strong', 'em', 'b', 'i', 'u', 's', 'strike',
    'code', 'pre', 'kbd', 'samp',
    'blockquote', 'q', 'cite',
    'ul', 'ol', 'li',
    'a', 'img',
    'table', 'thead', 'tbody', 'tr', 'th', 'td',
    'div', 'span',
    'details', 'summary',
    'sup', 'sub',
]

# Allowed HTML attributes
ALLOWED_ATTRIBUTES = {
    '*': ['class', 'id', 'title'],
    'a': ['href', 'title', 'target', 'rel'],
    'img': ['src', 'alt', 'title', 'width', 'height'],
    'code': ['class'],
    'pre': ['class'],
    'th': ['scope', 'colspan', 'rowspan'],
    'td': ['colspan', 'rowspan'],
}

# Allowed URL schemes
ALLOWED_PROTOCOLS = ['http', 'https', 'mailto', 'tel']

# CSS sanitizer for style attributes
CSS_SANITIZER = CSSSanitizer(
    allowed_css_properties=['color', 'background-color', 'font-weight', 'font-style']
)

# Patterns for dangerous content
DANGEROUS_PATTERNS = [
    # JavaScript
    re.compile(r'javascript:', re.IGNORECASE),
    re.compile(r'data:', re.IGNORECASE),
    re.compile(r'vbscript:', re.IGNORECASE),
    re.compile(r'on\w+\s*=', re.IGNORECASE),  # onclick, onload, etc.
    
    # SQL injection patterns
    re.compile(r'(\b(SELECT|INSERT|UPDATE|DELETE|DROP|UNION|ALTER)\b)', re.IGNORECASE),
    re.compile(r'(-{2}|;|\*/|/\*)', re.IGNORECASE),
    
    # Path traversal
    re.compile(r'\.\./'),
    re.compile(r'\.\.\\'),
]


class Sanitizer:
    """
    Input sanitization utilities.
    
    Provides methods for:
    - HTML sanitization (for markdown/rich text)
    - Plain text sanitization
    - SQL-safe string cleaning
    - File path validation
    - Email validation
    """
    
    @staticmethod
    def sanitize_html(
        content: str,
        allowed_tags: List[str] = None,
        allowed_attributes: Dict[str, List[str]] = None,
        strip: bool = True,
    ) -> str:
        """
        Sanitize HTML content to prevent XSS.
        
        Args:
            content: HTML content to sanitize
            allowed_tags: Custom list of allowed tags
            allowed_attributes: Custom attribute whitelist
            strip: Whether to strip disallowed tags (vs. escape them)
            
        Returns:
            Sanitized HTML string
        """
        if not content:
            return content
        
        tags = allowed_tags or ALLOWED_TAGS
        attrs = allowed_attributes or ALLOWED_ATTRIBUTES
        
        cleaned = bleach.clean(
            content,
            tags=tags,
            attributes=attrs,
            protocols=ALLOWED_PROTOCOLS,
            strip=strip,
            css_sanitizer=CSS_SANITIZER,
        )
        
        # Additional checks for dangerous patterns that might slip through
        for pattern in DANGEROUS_PATTERNS[:4]:  # Check JavaScript patterns
            if pattern.search(cleaned):
                logger.warning(f"Dangerous pattern detected in content after sanitization")
                # Re-clean with stricter settings
                cleaned = bleach.clean(cleaned, tags=[], strip=True)
                break
        
        return cleaned
    
    @staticmethod
    def sanitize_plain_text(content: str) -> str:
        """
        Sanitize plain text content.
        
        Args:
            content: Text to sanitize
            
        Returns:
            Sanitized text with HTML entities escaped
        """
        if not content:
            return content
        
        # Escape HTML entities
        escaped = html.escape(content)
        
        # Remove null bytes and other control characters
        escaped = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', escaped)
        
        return escaped
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """
        Sanitize a filename to prevent path traversal.
        
        Args:
            filename: Original filename
            
        Returns:
            Safe filename
        """
        if not filename:
            return "unnamed"
        
        # Remove path components
        filename = filename.replace('\\', '/').split('/')[-1]
        
        # Remove dangerous characters
        filename = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', filename)
        
        # Remove leading/trailing dots and spaces
        filename = filename.strip('. ')
        
        # Limit length
        if len(filename) > 255:
            name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
            max_name_len = 255 - len(ext) - 1
            filename = f"{name[:max_name_len]}.{ext}" if ext else name[:255]
        
        return filename or "unnamed"
    
    @staticmethod
    def sanitize_search_query(query: str) -> str:
        """
        Sanitize search query to prevent injection.
        
        Args:
            query: Search query string
            
        Returns:
            Sanitized query safe for database operations
        """
        if not query:
            return query
        
        # Remove SQL-like patterns
        sanitized = query
        
        # Escape special PostgreSQL full-text search operators
        special_chars = ['&', '|', '!', '(', ')', ':', '*', "'", '"', '\\']
        for char in special_chars:
            sanitized = sanitized.replace(char, ' ')
        
        # Remove multiple spaces
        sanitized = re.sub(r'\s+', ' ', sanitized).strip()
        
        # Limit length
        return sanitized[:500]
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """
        Validate email format.
        
        Args:
            email: Email address to validate
            
        Returns:
            True if valid email format
        """
        if not email:
            return False
        
        # Basic email pattern
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))
    
    @staticmethod
    def validate_uuid(value: str) -> bool:
        """
        Validate UUID format.
        
        Args:
            value: String to validate as UUID
            
        Returns:
            True if valid UUID format
        """
        if not value:
            return False
        
        pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
        return bool(re.match(pattern, value.lower()))
    
    @staticmethod
    def sanitize_json_string(value: str) -> str:
        """
        Sanitize a string that will be embedded in JSON.
        
        Args:
            value: String value
            
        Returns:
            JSON-safe string
        """
        if not value:
            return value
        
        # Remove null bytes
        value = value.replace('\x00', '')
        
        # Escape backslashes and quotes
        value = value.replace('\\', '\\\\')
        value = value.replace('"', '\\"')
        
        # Remove control characters
        value = re.sub(r'[\x00-\x1f]', '', value)
        
        return value
    
    @staticmethod
    def check_for_injection(value: str) -> tuple[bool, Optional[str]]:
        """
        Check if a string contains potential injection patterns.
        
        Args:
            value: String to check
            
        Returns:
            Tuple of (is_safe, detected_pattern)
        """
        if not value:
            return True, None
        
        for pattern in DANGEROUS_PATTERNS:
            if pattern.search(value):
                return False, pattern.pattern
        
        return True, None


class SanitizedString(str):
    """
    A string type that automatically sanitizes content.
    
    Use in Pydantic models for automatic sanitization.
    """
    
    @classmethod
    def __get_validators__(cls):
        yield cls.validate
    
    @classmethod
    def validate(cls, v):
        if not isinstance(v, str):
            raise ValueError('string required')
        return cls(Sanitizer.sanitize_plain_text(v))


class SanitizedHTML(str):
    """
    A string type that automatically sanitizes HTML content.
    
    Use in Pydantic models for rich text fields.
    """
    
    @classmethod
    def __get_validators__(cls):
        yield cls.validate
    
    @classmethod
    def validate(cls, v):
        if not isinstance(v, str):
            raise ValueError('string required')
        return cls(Sanitizer.sanitize_html(v))


# Pydantic validators for common use
def sanitize_content_validator(v: str) -> str:
    """Pydantic validator for sanitizing content."""
    if v:
        return Sanitizer.sanitize_html(v)
    return v


def sanitize_plain_validator(v: str) -> str:
    """Pydantic validator for plain text."""
    if v:
        return Sanitizer.sanitize_plain_text(v)
    return v


def validate_no_injection(v: str) -> str:
    """Pydantic validator that rejects potential injections."""
    if v:
        is_safe, pattern = Sanitizer.check_for_injection(v)
        if not is_safe:
            raise ValueError(f'Potentially dangerous content detected')
    return v


# Utility function for API endpoints
def sanitize_request_body(data: Dict[str, Any], html_fields: List[str] = None) -> Dict[str, Any]:
    """
    Sanitize all string fields in a request body.
    
    Args:
        data: Request body dictionary
        html_fields: Fields that should allow sanitized HTML
        
    Returns:
        Sanitized dictionary
    """
    html_fields = html_fields or ['content', 'description', 'body']
    
    def sanitize_value(key: str, value: Any) -> Any:
        if isinstance(value, str):
            if key in html_fields:
                return Sanitizer.sanitize_html(value)
            return Sanitizer.sanitize_plain_text(value)
        elif isinstance(value, dict):
            return {k: sanitize_value(k, v) for k, v in value.items()}
        elif isinstance(value, list):
            return [sanitize_value(key, item) for item in value]
        return value
    
    return {k: sanitize_value(k, v) for k, v in data.items()}
