"""
Deduplication service for leads
"""
import re


def normalize_email(email: str) -> str:
    """Normalize email for deduplication"""
    if not email:
        return ""
    return email.lower().strip()


def normalize_phone(phone: str) -> str:
    """Normalize phone number for deduplication (remove all non-digits)"""
    if not phone:
        return ""
    return re.sub(r'\D', '', phone)


def leads_match(email1: str, phone1: str, email2: str, phone2: str) -> bool:
    """
    Check if two leads match based on email or phone
    Returns True if either email or phone matches
    """
    email1_norm = normalize_email(email1)
    email2_norm = normalize_email(email2)
    phone1_norm = normalize_phone(phone1)
    phone2_norm = normalize_phone(phone2)
    
    # Match by email if both exist
    if email1_norm and email2_norm and email1_norm == email2_norm:
        return True
    
    # Match by phone if both exist
    if phone1_norm and phone2_norm and phone1_norm == phone2_norm:
        return True
    
    return False

