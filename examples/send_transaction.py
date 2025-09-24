#!/usr/bin/env python3
"""
Example: Send transaction using ECDSA client

This example demonstrates how to send transactions using the BismuthClientECDSA.
WARNING: This example is for demonstration purposes only. Do not send real transactions
without proper testing on testnet first.
"""

import os
import sys

# Add the parent directory to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bismuthclient_ecdsa import BismuthClientECDSA, BismuthAddress


def main():
    print("Bismuth ECDSA Transaction Sending Example")
    print("=" * 42)
    print("⚠️  WARNING: This is a demonstration only!")
    print("⚠️  Do not use for real transactions without proper testing!")
    print()

    # Create or load wallet
    wallet_file = "sender_wallet.json"
    client = BismuthClientECDSA(verbose=True)

    # Check if wallet exists
    if os.path.isfile(wallet_file):
        print(f"Loading existing wallet: {wallet_file}")
        if not client.load_wallet(wallet_file):
            print("❌ Failed to load existing wallet")
            return
    else:
        print(f"Creating new wallet: {wallet_file}")
        if not client.new_wallet(wallet_file, "Transaction Sender Wallet"):
            print("❌ Failed to create wallet")
            return

    print(f"✅ Wallet loaded: {client.address}")

    # Test connection
    try:
        if not client.is_connected():
            print("❌ Could not connect to Bismuth network")
            print("Make sure a Bismuth node is running on localhost:5658")
            return

        print("✅ Connected to Bismuth network")

        # Sync time
        if client.sync_time():
            print(f"🕐 Time synchronized (drift: {client.time_drift:.2f}s)")

    except Exception as e:
        print(f"❌ Connection error: {e}")
        return

    # Check current balance
    try:
        balance = client.balance()
        print(f"💰 Current balance: {balance:.8f} BIS")

        if balance <= 0:
            print("💸 Wallet has no balance - cannot send transactions")
            print("💡 Send some BIS to this address first: " + client.address)
            return

    except Exception as e:
        print(f"❌ Error checking balance: {e}")
        return

    print("\n" + "=" * 50)
    print("TRANSACTION SETUP")
    print("=" * 50)

    # Get transaction details interactively
    try:
        # Recipient address
        recipient = input("Recipient Bis1 address: ").strip()
        if not recipient:
            print("❌ No recipient address provided")
            return

        if not BismuthAddress.is_bis1_address(recipient):
            print("❌ Invalid Bis1 address format")
            return

        # Amount
        amount_str = input("Amount to send (BIS): ").strip()
        if not amount_str:
            print("❌ No amount provided")
            return

        try:
            amount = float(amount_str)
            if amount <= 0:
                print("❌ Amount must be positive")
                return
            if amount >= balance:
                print(f"❌ Amount ({amount}) exceeds available balance ({balance})")
                return
        except ValueError:
            print("❌ Invalid amount format")
            return

        # Optional operation
        operation = input("Operation (optional, press Enter for none): ").strip()

        # Optional data
        data = input("Data/Message (optional, press Enter for none): ").strip()

        print(f"\n📋 Transaction Summary:")
        print(f"   From: {client.address}")
        print(f"   To: {recipient}")
        print(f"   Amount: {amount:.8f} BIS")
        print(f"   Operation: {operation if operation else '(none)'}")
        print(f"   Data: {data if data else '(none)'}")

        # Confirmation
        confirm = input("\nSend this transaction? (y/N): ").strip().lower()
        if confirm not in ['y', 'yes']:
            print("❌ Transaction cancelled")
            return

        print("\n🚀 Sending transaction...")

        # Send the transaction
        txid = client.send(recipient, amount, operation, data)

        if txid:
            print(f"✅ Transaction sent successfully!")
            print(f"📝 Transaction ID: {txid}")
            print(f"🔗 You can check the transaction status on the Bismuth blockchain")

            # Check new balance
            try:
                new_balance = client.balance()
                print(f"💰 New balance: {new_balance:.8f} BIS")
            except Exception as e:
                print(f"⚠️  Could not fetch new balance: {e}")

        else:
            print("❌ Transaction failed")
            print("💡 Check the logs above for error details")

    except KeyboardInterrupt:
        print("\n❌ Transaction cancelled by user")
        return

    except Exception as e:
        print(f"❌ Error during transaction: {e}")
        return

    finally:
        client.close()

    print("\n🔚 Example completed")

    # Offer to keep or delete wallet
    if os.path.isfile(wallet_file):
        keep = input(f"\nKeep wallet file '{wallet_file}'? (Y/n): ").strip().lower()
        if keep in ['n', 'no']:
            os.remove(wallet_file)
            print(f"🗑️  Deleted wallet file: {wallet_file}")
        else:
            print(f"📁 Wallet file kept: {wallet_file}")


if __name__ == "__main__":
    main()