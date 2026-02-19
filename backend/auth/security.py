"""
Security utilities - Password hashing and wallet verification.
"""
import bcrypt
from typing import Optional


def hash_password(password: str) -> str:
    """Hash a plain text password."""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash."""
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))


def verify_wallet_signature(address: str, message: str, signature: str) -> bool:
    """
    Verify Ethereum wallet signature.
    Used for Web3 authentication.
    
    TODO: Implement with eth_account when web3 is installed.
    For now, returns False.
    """
    try:
        # from eth_account.messages import encode_defunct
        # from eth_account import Account
        # message_hash = encode_defunct(text=message)
        # recovered = Account.recover_message(message_hash, signature=signature)
        # return recovered.lower() == address.lower()
        return False
    except Exception:
        return False
