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
import json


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


def mnemonic_to_seed(mnemonic: str, passphrase: str = "") -> bytes:
    """Convert mnemonic to seed"""
    mnemo = Mnemonic("english")
    return mnemo.to_seed(mnemonic, passphrase)


def mnemonic_to_entropy(mnemonic: str) -> bytes:
    mnemo = Mnemonic("english")
    return mnemo.to_entropy(mnemonic)


def validate_mnemonic(mnemonic: str) -> bool:
    """Validate mnemonic phrase"""
    mnemo = Mnemonic("english")
    return mnemo.check(mnemonic)


def generate_wallet_from_mnemonic(mnemonic: str, passphrase: str = "") -> dict:
    """Generate wallet data from mnemonic phrase"""
    # Validate mnemonic
    if not validate_mnemonic(mnemonic):
        raise ValueError("Invalid mnemonic phrase")
    
    # Convert mnemonic to seed
    seed = mnemonic_to_seed(mnemonic, passphrase)
    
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
    
    test_message = '{"from":"me","to":"test","amount":"1000"}'
    test_sig_bytes = signing_key.sign(test_message.encode("utf-8")).signature
    test_sig_b64 = buffer_to_base64(test_sig_bytes)
    try:
        verify_key.verify(test_message.encode("utf-8"), test_sig_bytes)
        sig_valid = True
    except Exception:
        sig_valid = False
    
    return {
        'mnemonic': mnemonic,
        'privateKey': buffer_to_base64(private_key),
        'publicKey': buffer_to_hex(public_key),
        'address': address,
        'entropyHex': mnemonic_to_entropy(mnemonic).hex(),
        'seedHex': seed.hex(),
        'masterChainCodeHex': master_chain_code.hex(),
        'testMessage': test_message,
        'testSignatureBase64': test_sig_b64,
        'signatureValid': sig_valid
    }


def generate_new_mnemonic(word_count: int = 12) -> str:
    """Generate new mnemonic phrase"""
    mnemo = Mnemonic("english")
    
    # Determine strength based on word count
    # 12 words = 128 bits, 24 words = 256 bits
    strength = 128 if word_count == 12 else 256
    
    return mnemo.generate(strength=strength)


def print_wallet_info(wallet_data: dict, verbose: bool = False):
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
    
    if verbose:
        if 'entropyHex' in wallet_data:
            print(f"\nENTROPY:")
            print(f"{wallet_data['entropyHex']}")
        if 'seedHex' in wallet_data:
            print(f"\nSEED:")
            print(f"{wallet_data['seedHex']}")
        if 'masterChainCodeHex' in wallet_data:
            print(f"\nMASTER CHAIN:")
            print(f"{wallet_data['masterChainCodeHex']}")
        if 'testMessage' in wallet_data:
            print(f"\nTEST MESSAGE:")
            print(f"{wallet_data['testMessage']}")
        if 'testSignatureBase64' in wallet_data:
            print(f"\nTEST SIGNATURE:")
            print(f"{wallet_data['testSignatureBase64']}")
        if 'signatureValid' in wallet_data:
            print(f"\nSIGNATURE:")
            print("Yes" if wallet_data['signatureValid'] else "No")
        if 'savedToPath' in wallet_data and wallet_data['savedToPath']:
            print(f"\nWALLET SAVED TO:")
            print(f"{wallet_data['savedToPath']}")
    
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
  
  # Generate with verbose details and save to JSON
  python octra.py --generate --verbose --save octra_wallet.json
  
  # Recover using seed phrase with BIP39 passphrase
  python octra.py "your seed phrase" --passphrase "optional passphrase"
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
    
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Show extended wallet details (entropy, seed, chain, signature)'
    )
    
    parser.add_argument(
        '--passphrase',
        type=str,
        default='',
        help='Optional BIP39 passphrase to derive seed'
    )
    
    parser.add_argument(
        '--save',
        type=str,
        default='',
        help='Save wallet details to a JSON file at the given path'
    )

    parser.add_argument(
        '--seed-hex',
        type=str,
        default='',
        help='Provide BIP39 seed as hex to recover private key and address'
    )
    
    parser.add_argument(
        '--entropy-hex',
        type=str,
        default='',
        help='Provide BIP39 entropy as hex to recover mnemonic (and keys)'
    )
    
    args = parser.parse_args()
    
    try:
        if args.seed_hex:
            try:
                seed_bytes = bytes.fromhex(args.seed_hex)
            except ValueError:
                print("\n❌ Invalid --seed-hex (must be hex string)", file=sys.stderr)
                return
            master_private_key, master_chain_code = derive_master_key(seed_bytes)
            signing_key = SigningKey(master_private_key)
            verify_key = signing_key.verify_key
            private_key = bytes(signing_key)[:32]
            public_key = bytes(verify_key)
            address = create_octra_address(public_key)
            test_message = '{"from":"me","to":"test","amount":"1000"}'
            test_sig_bytes = signing_key.sign(test_message.encode("utf-8")).signature
            test_sig_b64 = buffer_to_base64(test_sig_bytes)
            try:
                verify_key.verify(test_message.encode("utf-8"), test_sig_bytes)
                sig_valid = True
            except Exception:
                sig_valid = False
            wallet_data = {
                'mnemonic': '',
                'privateKey': buffer_to_base64(private_key),
                'publicKey': buffer_to_hex(public_key),
                'address': address,
                'entropyHex': '',
                'seedHex': seed_bytes.hex(),
                'masterChainCodeHex': master_chain_code.hex(),
                'testMessage': test_message,
                'testSignatureBase64': test_sig_b64,
                'signatureValid': sig_valid
            }
        elif args.entropy_hex:
            try:
                entropy_bytes = bytes.fromhex(args.entropy_hex)
            except ValueError:
                print("\n❌ Invalid --entropy-hex (must be hex string)", file=sys.stderr)
                return
            mnemo = Mnemonic("english")
            mnemonic = mnemo.to_mnemonic(entropy_bytes)
            wallet_data = generate_wallet_from_mnemonic(mnemonic, args.passphrase)
            wallet_data['entropyHex'] = args.entropy_hex.lower()
        elif args.generate:
            # Generate new mnemonic
            mnemonic = generate_new_mnemonic(args.words)
            print(f"\n✅ Generated new {args.words}-word seed phrase")
            wallet_data = generate_wallet_from_mnemonic(mnemonic, args.passphrase)
        elif args.mnemonic:
            # Use provided mnemonic
            wallet_data = generate_wallet_from_mnemonic(args.mnemonic, args.passphrase)
        else:
            parser.print_help()
            return
        
        if args.save:
            try:
                with open(args.save, 'w', encoding='utf-8') as f:
                    json.dump(wallet_data, f, ensure_ascii=False, indent=2)
                wallet_data['savedToPath'] = args.save
            except Exception as e:
                print(f"\n❌ Failed to save wallet: {e}", file=sys.stderr)
        
        # Print wallet information
        print_wallet_info(wallet_data, verbose=args.verbose)
        
    except ValueError as e:
        print(f"\n❌ Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
