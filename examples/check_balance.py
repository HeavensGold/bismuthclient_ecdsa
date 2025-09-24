#!/usr/bin/env python3
"""
Example: Check balance using ECDSA client

This example demonstrates how to check balances using the BismuthClientECDSA.
"""

import os
import sys

# Add the parent directory to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bismuthclient_ecdsa import BismuthClientECDSA, BismuthAddress


def main():
    print("Bismuth ECDSA Balance Check Example")
    print("=" * 36)

    # Create client with verbose logging
    client = BismuthClientECDSA(verbose=True)

    print("Testing connection to Bismuth network...")
    try:
        # Test connection
        if client.is_connected():
            print("✅ Successfully connected to Bismuth network")

            # Sync time with server
            if client.sync_time():
                print(f"🕐 Time synchronized (drift: {client.time_drift:.2f}s)")

            # Get server info
            server_info = client.get_server_info()
            if server_info:
                print(f"🌐 Server status: {server_info.get('version', 'unknown')}")

        else:
            print("❌ Could not connect to Bismuth network")
            print("Make sure a Bismuth node is running on localhost:5658")
            return

    except Exception as e:
        print(f"❌ Connection error: {e}")
        return

    print("\n" + "=" * 50)

    # Test with some example addresses
    test_addresses = [
        # You can add known addresses here for testing
        "Bis1YourTestAddress123456789",  # Replace with a real Bis1 address
    ]

    # If no test addresses, create a temporary wallet for demonstration
    if not test_addresses or not BismuthAddress.is_bis1_address(test_addresses[0]):
        print("Creating temporary wallet for demonstration...")
        temp_wallet = "temp_balance_check_wallet.json"

        if client.new_wallet(temp_wallet, "Temporary Balance Check Wallet"):
            print(f"✅ Created temporary wallet: {client.address}")
            test_addresses = [client.address]

            # Clean up temp wallet file after use
            def cleanup_temp():
                if os.path.isfile(temp_wallet):
                    os.remove(temp_wallet)
                    print(f"🗑️  Cleaned up temporary wallet: {temp_wallet}")

        else:
            print("❌ Could not create temporary wallet")
            cleanup_temp = lambda: None

    print(f"\nChecking balances for {len(test_addresses)} address(es):")
    print("-" * 50)

    for i, address in enumerate(test_addresses, 1):
        print(f"\n{i}. Address: {address}")

        # Validate address format
        if BismuthAddress.is_bis1_address(address):
            print("   ✅ Valid Bis1 address format")
        else:
            print("   ⚠️  Invalid or non-Bis1 address format")
            continue

        try:
            # Get balance
            balance = client.balance(address)
            print(f"   💰 Balance: {balance:.8f} BIS")

            if balance > 0:
                print(f"   📈 Formatted: {balance:.3f} BIS")
            else:
                print("   💸 Empty wallet")

            # Get transaction history (last 10 transactions)
            print("   📋 Getting transaction history...")
            transactions = client.get_transactions(address, limit=10)

            if transactions:
                print(f"   📜 Found {len(transactions)} recent transaction(s):")
                for j, tx in enumerate(transactions[:3], 1):  # Show only first 3
                    print(f"      {j}. {tx.get('datetime', 'Unknown date')} - "
                          f"{tx.get('amount', '0')} BIS - "
                          f"{'Sent' if tx.get('address') == address else 'Received'}")
                if len(transactions) > 3:
                    print(f"      ... and {len(transactions) - 3} more")
            else:
                print("   📭 No transactions found")

        except Exception as e:
            print(f"   ❌ Error checking balance: {e}")

    # Cleanup if we created a temporary wallet
    try:
        cleanup_temp()
    except:
        pass

    # Close client connection
    client.close()
    print("\n🔚 Example completed")


if __name__ == "__main__":
    main()