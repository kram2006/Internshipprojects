"""
Test Script for Memory Travel Assistant API
============================================
This script performs basic validation tests on the /memory-travel-assistant endpoint.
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
ENDPOINT = "/memory-travel-assistant"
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
    - response (string, non-empty)
    - source (string, one of: llm, semantic_cache, exact_fingerprint, semantic_fingerprint, error)
    - metadata (object with fingerprint_hit, cache_hit, memories_retrieved)
    """
    # Check required top-level fields
    required_fields = ['response', 'source', 'metadata']
    for field in required_fields:
        if field not in data:
            return False, f"Missing required field: '{field}'"
    
    # Validate response
    if not isinstance(data['response'], str):
        return False, "Field 'response' must be a string"
    if len(data['response'].strip()) < 10:
        return False, "Field 'response' is too short (min 10 chars)"
    
    # Validate source
    valid_sources = ['llm', 'semantic_cache', 'exact_fingerprint', 'semantic_fingerprint', 'error']
    if not isinstance(data['source'], str):
        return False, "Field 'source' must be a string"
    if data['source'] not in valid_sources:
        return False, f"Field 'source' must be one of {valid_sources}, got '{data['source']}'"
    
    # Validate metadata
    if not isinstance(data['metadata'], dict):
        return False, "Field 'metadata' must be an object"
    
    metadata_fields = ['fingerprint_hit', 'cache_hit', 'memories_retrieved']
    for field in metadata_fields:
        if field not in data['metadata']:
            return False, f"Missing field in metadata: '{field}'"
    
    # Validate metadata types
    if not isinstance(data['metadata']['fingerprint_hit'], bool):
        return False, "metadata.fingerprint_hit must be a boolean"
    
    if not isinstance(data['metadata']['cache_hit'], bool):
        return False, "metadata.cache_hit must be a boolean"
    
    # memories_retrieved should be a list of strings
    if not isinstance(data['metadata']['memories_retrieved'], list):
        return False, "metadata.memories_retrieved must be an array"
    
    for i, memory in enumerate(data['metadata']['memories_retrieved']):
        if not isinstance(memory, str):
            return False, f"metadata.memories_retrieved[{i}] must be a string"
    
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
            logger.log(f"Source: {data.get('source', 'N/A')}")
            
            # Log metadata
            metadata = data.get('metadata', {})
            logger.log(f"\n--- Metadata ---")
            logger.log(f"Fingerprint Hit: {metadata.get('fingerprint_hit', 'N/A')}")
            logger.log(f"Cache Hit: {metadata.get('cache_hit', 'N/A')}")
            logger.log(f"Memories Retrieved: {len(metadata.get('memories_retrieved', []))} memories")
            
            # Log response content (file only)
            logger.log(f"\n--- Assistant Response ---", file_only=True)
            logger.log(data.get('response', 'N/A'), file_only=True)
            
            # Log memories (file only)
            if metadata.get('memories_retrieved'):
                logger.log(f"\n--- Retrieved Memories ---", file_only=True)
                for i, memory in enumerate(metadata['memories_retrieved'], 1):
                    logger.log(f"{i}. {memory}", file_only=True)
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

        elif response.status_code == 400 and not expect_success:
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
    logger.log("Memory Travel Assistant API - Test Suite", Colors.BOLD + Colors.BLUE)
    logger.log("="*70, Colors.BOLD + Colors.BLUE)
    logger.log("\nThis test validates schema compliance and basic functionality.\n")

    # Define test cases
    test_cases = [
        {
            "name": "Test 1: First Query from User (Tokyo)",
            "payload": {
                "query": "I want to visit Delhi in spring"
            },
            "expect_success": True
        },
        {
            "name": "Test 2: Follow-up Query (Same User)",
            "payload": {
                "query": "What about budget-friendly hotels?"
            },
            "expect_success": True
        },
        {
            "name": "Test 3: Query about Paris",
            "payload": {
                "query": "I'm planning a trip to Paris for museums and local cuisine"
            },
            "expect_success": True
        },
        {
            "name": "Test 4: Exact Duplicate Query (Should Hit Fingerprint Cache)",
            "payload": {
                "query": "I want to visit Tokyo in spring to see cherry blossoms"
            },
            "expect_success": True
        },
        {
            "name": "Test 5: Similar Query (Should Hit Semantic Cache)",
            "payload": {
                "query": "i want to visit tokyo in spring to see cherry blossoms!"
            },
            "expect_success": True
        },
        {
            "name": "Test 6: Empty Query (Should Return 400)",
            "payload": {
                "query": ""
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
