# ECDSA BismuthClient Implementation Plan

## Overview
Create an ECDSA-enabled version of BismuthClient that supports Bis1 addresses and ECDSA transaction signing, following the architecture patterns of the existing RSA-based implementation.

## Directory Structure
```
ecdsa/
├── bismuthclient_ecdsa/
│   ├── __init__.py
│   ├── bismuth_ecdsa_wallet.py      # ECDSA wallet management
│   ├── bismuth_ecdsa_client.py      # Main ECDSA client
│   ├── bismuth_ecdsa_crypto.py      # ECDSA cryptographic operations
│   └── bismuth_address.py           # Bis1 address generation
├── examples/
│   ├── generate_wallet.py
│   ├── send_transaction.py
│   └── check_balance.py
├── tests/
│   ├── test_address_generation.py
│   ├── test_signature.py
│   └── test_transactions.py
├── requirements.txt
├── setup.py
└── README.md
```

## Implementation Steps

### 1. Core ECDSA Cryptography Module (`bismuth_ecdsa_crypto.py`)
- ECDSA key generation using secp256k1 curve
- Signature creation and verification
- Public/private key encoding (hex, base64)
- Message formatting for Bismuth network

### 2. Bis1 Address Module (`bismuth_address.py`)
- Address generation from private keys
- Support for compressed/uncompressed public keys
- Network prefix handling (mainnet/testnet)
- Base58Check encoding

### 3. ECDSA Wallet Class (`bismuth_ecdsa_wallet.py`)
- Wallet file management (new JSON format for ECDSA)
- Key storage and retrieval
- Transaction signing interface
- Compatible with existing BismuthWallet interface

### 4. ECDSA Client Class (`bismuth_ecdsa_client.py`)
- Extends/inherits from existing BismuthClient
- Override RSA-specific methods with ECDSA implementations
- Maintain compatibility with existing RPC connections
- Support for both Bis1 (ECDSA) and legacy (RSA) addresses

### 5. Integration Features
- Reuse existing modules:
  - `rpcconnections.py` for network communication
  - `bismuthformat.py` for data formatting
  - `bismuthutil.py` for utilities
- Maintain compatibility with existing server infrastructure

## Key Technical Decisions

### Wallet Format
New JSON wallet format for ECDSA:
```json
{
  "type": "ECDSA",
  "curve": "secp256k1",
  "address": "Bis1...",
  "private_key": "hex_encoded",
  "public_key": "hex_encoded",
  "compressed": true,
  "encrypted": false
}
```

### Dependencies
- `ecdsa` - ECDSA operations
- `base58` - Address encoding
- `polysign` - Existing signing infrastructure
- `pycryptodomex` - Additional crypto operations
- `requests` - HTTP operations (from existing)

### Transaction Format
Maintain exact compatibility with existing format:
- Tuple structure: `(timestamp, sender, recipient, amount, operation, data)`
- Decimal formatting: 2 decimals for timestamp, 8 for amount
- Base64 encoding for network submission

## Testing Strategy
1. Unit tests for address generation matching known test vectors
2. Signature verification tests
3. Integration tests with local Bismuth node
4. Compatibility tests with existing BismuthClient

## Example Usage
```python
from bismuthclient_ecdsa import BismuthClientECDSA

# Initialize client
client = BismuthClientECDSA()

# Create new ECDSA wallet
client.new_ecdsa_wallet("wallet_ecdsa.json")

# Load wallet
client.load_wallet("wallet_ecdsa.json")

# Send transaction
txid = client.send(
    recipient="Bis1RecipientAddress",
    amount=1.5,
    operation="",
    data=""
)
```

## Benefits
- Modern ECDSA cryptography (secp256k1)
- Shorter addresses (Bis1 format)
- Compatible with existing infrastructure
- Maintains backward compatibility
- Follows established code patterns

## Implementation Order
1. Set up project structure and dependencies
2. Implement `bismuth_address.py` (address generation)
3. Implement `bismuth_ecdsa_crypto.py` (cryptographic operations)
4. Implement `bismuth_ecdsa_wallet.py` (wallet management)
5. Implement `bismuth_ecdsa_client.py` (main client)
6. Create examples and documentation
7. Add comprehensive tests
8. Integration testing with Bismuth network