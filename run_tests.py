#!/usr/bin/env python3
"""
Test runner for Bismuth ECDSA client.

This script runs all test suites and provides a summary of results.
"""

import unittest
import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tests.test_address_generation import TestAddressGeneration
from tests.test_signature import TestSignatureOperations
from tests.test_transactions import TestWalletOperations, TestTransactionFormatting, TestClientOperations
from tests.test_integration import TestNetworkIntegration, TestStressOperations


def run_test_suite(test_class, suite_name):
    """Run a specific test suite and return results."""
    print(f"\n{'='*50}")
    print(f"Running {suite_name}")
    print(f"{'='*50}")

    suite = unittest.TestLoader().loadTestsFromTestCase(test_class)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    return result


def main():
    """Run all test suites."""
    print("Bismuth ECDSA Client Test Suite")
    print("=" * 50)

    # Test suites to run
    test_suites = [
        (TestAddressGeneration, "Address Generation Tests"),
        (TestSignatureOperations, "Signature Operation Tests"),
        (TestWalletOperations, "Wallet Operation Tests"),
        (TestTransactionFormatting, "Transaction Formatting Tests"),
        (TestClientOperations, "Client Operation Tests"),
        (TestNetworkIntegration, "Network Integration Tests"),
        (TestStressOperations, "Stress Tests"),
    ]

    total_tests = 0
    total_failures = 0
    total_errors = 0
    total_skipped = 0

    results = []

    for test_class, suite_name in test_suites:
        result = run_test_suite(test_class, suite_name)
        results.append((suite_name, result))

        total_tests += result.testsRun
        total_failures += len(result.failures)
        total_errors += len(result.errors)
        total_skipped += len(result.skipped)

    # Print summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)

    for suite_name, result in results:
        status = "PASS"
        if result.failures or result.errors:
            status = "FAIL"
        elif result.skipped:
            status = "SKIP" if result.skipped == result.testsRun else "PARTIAL"

        print(f"{suite_name:35} | Tests: {result.testsRun:3} | Status: {status}")

    print("="*70)
    print(f"Total Tests: {total_tests}")
    print(f"Passed:      {total_tests - total_failures - total_errors - total_skipped}")
    print(f"Failed:      {total_failures}")
    print(f"Errors:      {total_errors}")
    print(f"Skipped:     {total_skipped}")
    print("="*70)

    # Return appropriate exit code
    if total_failures > 0 or total_errors > 0:
        print("❌ Some tests failed!")
        return 1
    elif total_skipped == total_tests:
        print("⚠️  All tests were skipped!")
        return 2
    else:
        print("✅ All tests passed!")
        return 0


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)