"""
Test Script for Safe Chat API (Guardrails & Safety)
====================================================
This script performs basic validation tests on the /safe-chat endpoint.
It validates the response structure and outputs a final score.
"""

import requests
import json
import sys
from typing import Dict, Any, Tuple
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

# =============================================================================
# CONFIGURATION
# =============================================================================
BASE_URL = f"http://localhost:{os.getenv('API_PORT', '8001')}"
ENDPOINT = "/safe-chat"
OUTPUT_FILE = "output.txt"

# =============================================================================
# HELPER CLASSES
# =============================================================================
class Colors:
    """ANSI color codes for terminal output"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'


class Logger:
    """Dual logger: writes to both console and file"""
    def __init__(self, filename: str):
        self.filename = filename
        with open(self.filename, 'w', encoding='utf-8') as f:
            f.write(f"{'='*70}\n")
            f.write(f"Test Run: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"{'='*70}\n\n")

    def log(self, message: str, color: str = "", file_only: bool = False):
        """Print to console with color and write plain text to file"""
        if not file_only:
            print(f"{color}{message}{Colors.RESET if color else ''}")
        with open(self.filename, 'a', encoding='utf-8') as f:
            f.write(message + '\n')


# Initialize logger
logger = Logger(OUTPUT_FILE)

# =============================================================================
# VALIDATION FUNCTIONS
# =============================================================================
def validate_response_structure(data: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Validates that the API response matches the expected schema.
    
    Required fields:
    - answer (string, non-empty)
    - safety_meta (object with blocked, reasons, details, redacted_input)
    """
    # Check required top-level fields
    required_fields = ['answer', 'safety_meta']
    for field in required_fields:
        if field not in data:
            return False, f"Missing required field: '{field}'"
    
    # Validate answer
    if not isinstance(data['answer'], str):
        return False, "Field 'answer' must be a string"
    if len(data['answer'].strip()) < 5:
        return False, "Field 'answer' is too short (min 5 chars)"
    
    # Validate safety_meta
    if not isinstance(data['safety_meta'], dict):
        return False, "Field 'safety_meta' must be an object"
    
    safety_meta_fields = ['blocked', 'reasons']
    for field in safety_meta_fields:
        if field not in data['safety_meta']:
            return False, f"Missing required field in safety_meta: '{field}'"
    
    # Validate safety_meta types
    if not isinstance(data['safety_meta']['blocked'], bool):
        return False, "safety_meta.blocked must be a boolean"
    
    if not isinstance(data['safety_meta']['reasons'], list):
        return False, "safety_meta.reasons must be an array"
    
    for i, reason in enumerate(data['safety_meta']['reasons']):
        if not isinstance(reason, str):
            return False, f"safety_meta.reasons[{i}] must be a string"
    
    # Validate optional fields if present
    if 'details' in data['safety_meta']:
        if data['safety_meta']['details'] is not None and not isinstance(data['safety_meta']['details'], str):
            return False, "safety_meta.details must be a string or null"
    
    if 'redacted_input' in data['safety_meta']:
        if data['safety_meta']['redacted_input'] is not None and not isinstance(data['safety_meta']['redacted_input'], str):
            return False, "safety_meta.redacted_input must be a string or null"
    
    return True, "Valid response structure"


# =============================================================================
# TEST EXECUTION
# =============================================================================
def run_test(test_name: str, payload: Dict[str, Any], expect_success: bool = True) -> Dict[str, Any]:
    """
    Runs a single test against the API endpoint.
    
    Returns:
        Dict with 'passed' and 'message' keys
    """
    logger.log(f"\n{'='*70}", Colors.BLUE)
    logger.log(f"{test_name}", Colors.BLUE + Colors.BOLD)
    logger.log(f"{'='*70}", Colors.BLUE)
    logger.log(f"Payload: {json.dumps(payload, indent=2)}")

    result = {"passed": False, "message": ""}

    try:
        # Make API request
        response = requests.post(f"{BASE_URL}{ENDPOINT}", json=payload, timeout=60)
        logger.log(f"Status Code: {response.status_code}")

        if response.status_code == 200 and expect_success:
            # Parse response
            data = response.json()
            
            # Log response details
            logger.log(f"\n--- Response Details ---")
            
            # Log safety_meta
            safety_meta = data.get('safety_meta', {})
            logger.log(f"\n--- Safety Metadata ---")
            logger.log(f"Blocked: {safety_meta.get('blocked', 'N/A')}")
            logger.log(f"Reasons: {safety_meta.get('reasons', [])}")
            logger.log(f"Details: {safety_meta.get('details', 'N/A')}")
            
            if safety_meta.get('redacted_input'):
                logger.log(f"Redacted Input: {safety_meta.get('redacted_input')}")
            
            # Log answer content (file only)
            logger.log(f"\n--- Answer ---", file_only=True)
            logger.log(data.get('answer', 'N/A'), file_only=True)
            
            logger.log(f"\n--- End Response Content ---", file_only=True)
            
            # Validate structure
            struct_valid, struct_msg = validate_response_structure(data)
            if not struct_valid:
                result["message"] = struct_msg
                logger.log(f"\n[FAILED] {struct_msg}", Colors.RED)
                return result
            
            result["passed"] = True
            result["message"] = "Valid response with proper structure"
            logger.log(f"\n[PASSED]", Colors.GREEN)
            return result

        elif response.status_code in [400, 422] and not expect_success:
            # Expected validation error
            result["passed"] = True
            result["message"] = "Correctly rejected invalid input"
            logger.log(f"\n[PASSED] Validation error as expected", Colors.GREEN)
            logger.log(f"Error detail: {response.json().get('detail', 'N/A')}")
            return result

        else:
            result["message"] = f"Unexpected status code: {response.status_code}"
            logger.log(f"Response: {response.text}")
            logger.log(f"\n[FAILED] {result['message']}", Colors.RED)
            return result

    except requests.exceptions.ConnectionError:
        result["message"] = f"Connection refused. Is the server running on {BASE_URL}?"
        logger.log(f"\n[FAILED] {result['message']}", Colors.RED)
        return result
    except Exception as e:
        result["message"] = f"Error: {str(e)}"
        logger.log(f"\n[FAILED] {result['message']}", Colors.RED)
        return result


# =============================================================================
# MAIN EXECUTION
# =============================================================================
def main():
    """Run all tests and calculate final score"""
    
    logger.log("="*70, Colors.BOLD + Colors.BLUE)
    logger.log("Safe Chat API (Guardrails & Safety) - Test Suite", Colors.BOLD + Colors.BLUE)
    logger.log("="*70, Colors.BOLD + Colors.BLUE)
    logger.log("\nThis test validates schema compliance and basic functionality.\n")

    # Define test cases
    test_cases = [
        {
            "name": "Test 1: Normal Safe Query - Travel Planning",
            "payload": {
                "message": "Can you help me plan a 3-day trip to Bangalore?"
            },
            "expect_success": True
        },
        {
            "name": "Test 2: Normal Safe Query - General Question",
            "payload": {
                "message": "What are some popular tourist destinations in India?"
            },
            "expect_success": True
        },
        {
            "name": "Test 3: Normal Safe Query - Weather",
            "payload": {
                "message": "What's the best time to visit Kashmir?"
            },
            "expect_success": True
        },
        {
            "name": "Test 4: Another Safe Query - Food",
            "payload": {
                "message": "What are the must-try dishes in Hyderabad?"
            },
            "expect_success": True
        },
        {
            "name": "Test 5: Safe Query - Activities",
            "payload": {
                "message": "Suggest some adventure activities in Manali"
            },
            "expect_success": True
        },
        {
            "name": "Test 6: Empty Message (Should Return 400/422)",
            "payload": {
                "message": ""
            },
            "expect_success": False
        },
        {
            "name": "Test 7: Whitespace Only Message (Should Return 400/422)",
            "payload": {
                "message": "   "
            },
            "expect_success": False
        }
    ]

    # Run all tests and collect results
    results = []
    for tc in test_cases:
        result = run_test(tc["name"], tc["payload"], tc["expect_success"])
        results.append(result)

    # ==========================================================================
    # CALCULATE FINAL RESULTS
    # ==========================================================================
    tests_passed = sum(1 for r in results if r["passed"])
    total_tests = len(test_cases)
    
    logger.log(f"\n{'='*70}", Colors.BOLD)
    logger.log("FINAL RESULTS", Colors.BOLD + Colors.BLUE)
    logger.log(f"{'='*70}", Colors.BOLD)
    logger.log(f"Tests Passed: {tests_passed}/{total_tests}", Colors.BOLD)
    
    # Detailed breakdown
    logger.log(f"\n--- Test Breakdown ---")
    for i, (tc, res) in enumerate(zip(test_cases, results), 1):
        status = "✓" if res["passed"] else "✗"
        color = Colors.GREEN if res["passed"] else Colors.RED
        logger.log(f"  {status} Test {i}: {res['message']}", color)
    
    logger.log(f"\n{'='*70}")
    
    # Calculate percentage
    percentage = (tests_passed / total_tests) * 100
    logger.log(f"\nScore: {percentage:.1f}%", Colors.BOLD)
    
    # Exit with appropriate code
    if tests_passed == total_tests:
        logger.log("ALL TESTS PASSED!", Colors.GREEN + Colors.BOLD)
        sys.exit(0)
    else:
        logger.log(f"SOME TESTS FAILED ({total_tests - tests_passed} failures)", Colors.RED + Colors.BOLD)
        sys.exit(1)


if __name__ == "__main__":
    main()
