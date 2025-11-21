# Octra Wallet CLI Tool

Python CLI tool to generate Octra wallet data from seed phrase (mnemonic).

## Features

- ✅ Generate wallet from existing seed phrase
- ✅ Generate new random seed phrase (12 or 24 words)
- ✅ Display:
  - Wallet Address
  - Private Key (Base64)
  - Public Key (Hex)
  - Mnemonic Phrase

## Installation

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

Required dependencies:
- `mnemonic` - for BIP39 mnemonic generation/validation
- `PyNaCl` - for Ed25519 cryptography

### 2. Verify Installation

```bash
python octra.py --help
```

## Usage

### Generate Wallet from Existing Seed Phrase

```bash
python octra.py "your twelve word seed phrase goes here today"
```

### Generate New Wallet with Random Seed Phrase

Generate with 12 words (default):
```bash
python octra.py --generate
```

Generate with 24 words:
```bash
python octra.py --generate --words 24
```

## Example Output

```
============================================================
OCTRA WALLET INFORMATION
============================================================

MNEMONIC PHRASE:
abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about

WALLET ADDRESS:
octAuNz35Tc3Bfcurox4c82aZMLN3RvXDJ1T9HVTwqK7et6

PRIVATE KEY (Base64):
HrmRVVuh1mno8y896SAUSVktK8tP/w8k5alOEJ8VEDE=

PUBLIC KEY (Hex):
1e0336c5bfca95c1b6b6cff4e191142f8ef2dd2ebde87b3d78e7783e054779d9

============================================================
⚠️  SECURITY WARNING:
- Keep this information secure and never share it
- Anyone with access can control your wallet
============================================================
```

## Technical Implementation

This tool implements the same algorithms as the JavaScript version:

1. **Mnemonic to Seed**: Uses BIP39 to convert mnemonic to seed
2. **Master Key Derivation**: HMAC-SHA512 with key "Octra seed"
3. **Key Pair Generation**: Ed25519 signing key pair using NaCl
4. **Address Creation**: SHA-256 hash of public key, Base58 encoded, prefixed with "oct"

## Security

⚠️ **IMPORTANT**: 
- Private key and mnemonic phrase provide full access to your wallet
- Never share this information with anyone
- Store in a secure and encrypted location
- Delete output from terminal/files after securely backing up

## Compatibility

This tool is 100% compatible with the existing JavaScript implementation in the Octra Extension project. Wallets generated with this tool can be used in the extension and vice versa.

## Troubleshooting

### Error: "Invalid mnemonic phrase"
- Ensure your seed phrase is valid (12 or 24 words)
- Words must be from the BIP39 wordlist
- Check spelling and spacing

### Error: "ModuleNotFoundError"
- Run `pip install -r requirements.txt`
- Ensure you're using Python 3.7+

## License

Same as the Octra Extension project license.
