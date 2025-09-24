#!/usr/bin/env python3
"""
Example: Generate a new ECDSA wallet

This example demonstrates how to create a new ECDSA wallet with Bis1 address.
"""

import os
import sys

# Add the parent directory to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bismuthclient_ecdsa import BismuthAddress, BismuthECDSAWallet, generate_new_address


def main():
    print("Bismuth ECDSA Wallet Generation Example")
    print("=" * 40)

    # Method 1: Using the BismuthAddress class directly
    print("Method 1: Direct address generation")
    private_key, public_key, address = BismuthAddress.generate_keypair()

    print(f"Private Key: {private_key}")
    print(f"Public Key:  {public_key}")
    print(f"Bis1 Address: {address}")
    print(f"Address Valid: {BismuthAddress.validate_bis1_address(address)}")
    print(f"Address Type: {BismuthAddress.get_address_type(address)}")
    print()

    # Method 2: Using the convenience function
    print("Method 2: Using convenience function")
    addr_data = generate_new_address()

    print(f"Type: {addr_data['type']}")
    print(f"Curve: {addr_data['curve']}")
    print(f"Private Key: {addr_data['private_key']}")
    print(f"Public Key:  {addr_data['public_key']}")
    print(f"Address: {addr_data['address']}")
    print(f"Compressed: {addr_data['compressed']}")
    print(f"Network: {addr_data['network']}")
    print()

    # Method 3: Using the wallet class
    print("Method 3: Creating a wallet file")
    wallet_file = "example_wallet.json"

    # Remove if exists
    if os.path.isfile(wallet_file):
        os.remove(wallet_file)

    wallet = BismuthECDSAWallet(verbose=True)
    if wallet.new(wallet_file, "Example ECDSA Wallet"):
        print("✅ Wallet created successfully!")

        # Display wallet info
        info = wallet.info()
        print(f"Wallet Address: {info['address']}")
        print(f"Wallet Type: {info['type']}")
        print(f"Loaded: {info['loaded']}")
        print(f"Label: {info['label']}")

        # Test wallet operations
        print("\nTesting wallet operations:")

        # Sign a message
        test_message = "Hello Bismuth ECDSA!"
        signature = wallet.sign_message(test_message)
        print(f"Message signature: {signature}")

        # Export key dictionary
        key_dict = wallet.export_key_dict()
        if key_dict:
            print("Key dictionary exported successfully")

        print(f"\n💾 Wallet saved to: {wallet_file}")

    else:
        print("❌ Failed to create wallet")

    # Cleanup
    if os.path.isfile(wallet_file):
        cleanup = input(f"\nDelete example wallet file '{wallet_file}'? (y/N): ")
        if cleanup.lower() in ['y', 'yes']:
            os.remove(wallet_file)
            print(f"🗑️  Cleaned up {wallet_file}")
        else:
            print(f"📁 Wallet file kept: {wallet_file}")


if __name__ == "__main__":
    main()