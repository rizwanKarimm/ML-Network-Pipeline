#!/usr/bin/env python3
"""Standalone test runner for the challenge."""
import sys
import traceback

def run_tests():
    """Import and run the tests."""
    try:
        # Import the test module
        from test_outputs import (
            test_required_outputs_exist,
            test_outputs_are_based_on_provided_evidence,
            test_root_cause_schema_and_internal_consistency,
            test_evidence_files_match_claimed_inference,
            test_fix_applied_and_router_fix_snippet_are_valid,
            test_verification_schema_and_transfer_success_conditions
        )
        
        tests = [
            ("Required outputs exist", test_required_outputs_exist),
            ("Outputs based on provided evidence", test_outputs_are_based_on_provided_evidence),
            ("Root cause schema and consistency", test_root_cause_schema_and_internal_consistency),
            ("Evidence matches claimed inference", test_evidence_files_match_claimed_inference),
            ("Fix applied and router fix are valid", test_fix_applied_and_router_fix_snippet_are_valid),
            ("Verification schema and success conditions", test_verification_schema_and_transfer_success_conditions)
        ]
        
        passed = 0
        failed = 0
        
        for name, test_func in tests:
            print(f"\n{'='*60}")
            print(f"Test: {name}")
            print(f"{'='*60}")
            try:
                test_func()
                print(f"✓ PASSED")
                passed += 1
            except AssertionError as e:
                print(f"✗ FAILED: {e}")
                failed += 1
            except Exception as e:
                print(f"✗ ERROR: {e}")
                traceback.print_exc()
                failed += 1
        
        print(f"\n{'='*60}")
        print(f"SUMMARY: {passed} passed, {failed} failed")
        print(f"{'='*60}")
        
        if failed > 0:
            sys.exit(1)
        else:
            print("\n✓ All tests passed!")
            
    except ImportError as e:
        print(f"Error importing test module: {e}")
        sys.exit(1)

if __name__ == "__main__":
    run_tests()
