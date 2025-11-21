#!/usr/bin/env python3
"""
Octra Wallet CLI Tool
Generate wallet data from seed phrase (mnemonic)

Usage:
    python octra.py "your seed phrase here"
    python octra.py --generate
"""

import sys
import argparse
import hashlib
import hmac
from mnemonic import Mnemonic
from nacl.signing import SigningKey
import base64


def buffer_to_hex(buffer: bytes) -> str:
    """Convert bytes to hex string"""
    return buffer.hex()


def buffer_to_base64(buffer: bytes) -> str:
    """Convert bytes to base64 string"""
    return base64.b64encode(buffer).decode('utf-8')


def base58_encode(buffer: bytes) -> str:
    """Encode bytes to base58 string"""
    BASE58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    
    if len(buffer) == 0:
        return ""
    
    # Convert bytes to integer
    num = int.from_bytes(buffer, byteorder='big')
    encoded = ""
    
    while num > 0:
        remainder = num % 58
        num = num // 58
        encoded = BASE58_ALPHABET[remainder] + encoded
    
    # Add '1' for each leading zero byte
    for byte in buffer:
        if byte == 0:
            encoded = '1' + encoded
        else:
            break
    
    return encoded


def create_octra_address(public_key: bytes) -> str:
    """Create Octra address from public key"""
    # SHA-256 hash of public key
    hash_bytes = hashlib.sha256(public_key).digest()
    
    # Base58 encode the hash
    base58_hash = base58_encode(hash_bytes)
    
    # Add 'oct' prefix
    return "oct" + base58_hash


def derive_master_key(seed: bytes) -> tuple[bytes, bytes]:
    """Derive master key from seed using HMAC-SHA512"""
    key = b"Octra seed"
    
    # HMAC-SHA512
    mac = hmac.new(key, seed, hashlib.sha512).digest()
    
    # Split into private key and chain code
    master_private_key = mac[:32]
    master_chain_code = mac[32:64]
    
    return master_private_key, master_chain_code


def mnemonic_to_seed(mnemonic: str) -> bytes:
    """Convert mnemonic to seed"""
    mnemo = Mnemonic("english")
    return mnemo.to_seed(mnemonic)


def validate_mnemonic(mnemonic: str) -> bool:
    """Validate mnemonic phrase"""
    mnemo = Mnemonic("english")
    return mnemo.check(mnemonic)


def generate_wallet_from_mnemonic(mnemonic: str) -> dict:
    """Generate wallet data from mnemonic phrase"""
    # Validate mnemonic
    if not validate_mnemonic(mnemonic):
        raise ValueError("Invalid mnemonic phrase")
    
    # Convert mnemonic to seed
    seed = mnemonic_to_seed(mnemonic)
    
    # Derive master key
    master_private_key, master_chain_code = derive_master_key(seed)
    
    # Create signing key pair using nacl
    signing_key = SigningKey(master_private_key)
    verify_key = signing_key.verify_key
    
    # Get private and public keys
    private_key = bytes(signing_key)[:32]  # First 32 bytes
    public_key = bytes(verify_key)
    
    # Create Octra address
    address = create_octra_address(public_key)
    
    return {
        'mnemonic': mnemonic,
        'privateKey': buffer_to_base64(private_key),
        'publicKey': buffer_to_hex(public_key),
        'address': address
    }


def generate_new_mnemonic(word_count: int = 12) -> str:
    """Generate new mnemonic phrase"""
    mnemo = Mnemonic("english")
    
    # Determine strength based on word count
    # 12 words = 128 bits, 24 words = 256 bits
    strength = 128 if word_count == 12 else 256
    
    return mnemo.generate(strength=strength)


def print_wallet_info(wallet_data: dict):
    """Print wallet information in a formatted way"""
    print("\n" + "="*60)
    print("OCTRA WALLET INFORMATION")
    print("="*60)
    
    if 'mnemonic' in wallet_data and wallet_data['mnemonic']:
        print(f"\nMNEMONIC PHRASE:")
        print(f"{wallet_data['mnemonic']}")
    
    print(f"\nWALLET ADDRESS:")
    print(f"{wallet_data['address']}")
    
    print(f"\nPRIVATE KEY (Base64):")
    print(f"{wallet_data['privateKey']}")
    
    print(f"\nPUBLIC KEY (Hex):")
    print(f"{wallet_data['publicKey']}")
    
    print("\n" + "="*60)
    print("⚠️  SECURITY WARNING:")
    print("- Keep this information secure and never share it")
    print("- Anyone with access can control your wallet")
    print("="*60 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description='Octra Wallet CLI - Generate wallet data from seed phrase',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate wallet from existing seed phrase
  python octra.py "your twelve word seed phrase here"
  
  # Generate new wallet with random seed phrase
  python octra.py --generate
  
  # Generate new wallet with 24 words
  python octra.py --generate --words 24
        """
    )
    
    parser.add_argument(
        'mnemonic',
        nargs='?',
        help='Seed phrase (mnemonic) to generate wallet from'
    )
    
    parser.add_argument(
        '-g', '--generate',
        action='store_true',
        help='Generate a new random seed phrase'
    )
    
    parser.add_argument(
        '-w', '--words',
        type=int,
        choices=[12, 24],
        default=12,
        help='Number of words for generated mnemonic (default: 12)'
    )
    
    args = parser.parse_args()
    
    try:
        if args.generate:
            # Generate new mnemonic
            mnemonic = generate_new_mnemonic(args.words)
            print(f"\n✅ Generated new {args.words}-word seed phrase")
            wallet_data = generate_wallet_from_mnemonic(mnemonic)
        elif args.mnemonic:
            # Use provided mnemonic
            wallet_data = generate_wallet_from_mnemonic(args.mnemonic)
        else:
            parser.print_help()
            return
        
        # Print wallet information
        print_wallet_info(wallet_data)
        
    except ValueError as e:
        print(f"\n❌ Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
