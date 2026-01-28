"""
Sample Test Script for Travel Assistant API
This script tests the /travel-assistant endpoint and logs results to output.txt
"""

import requests
import json
import sys
from typing import Dict, Any
from datetime import datetime
from dotenv import load_dotenv
import os
import time  # ✅ ADDED FOR RATE LIMIT DELAYS

# Configuration
load_dotenv()
BASE_URL = f"http://localhost:{os.getenv('API_PORT', '8001')}"
ENDPOINT = "/travel-assistant"
OUTPUT_FILE = "output.txt"

class Colors:
    """ANSI color codes for terminal output"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

class Logger:
    """Dual logger to write to both console and file"""

    def __init__(self, filename):
        self.filename = filename
        # Write header to file
        with open(self.filename, 'a', encoding='utf-8') as f:
            f.write(f"\n{'='*70}\n")
            f.write(f"Test Run: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"{'='*70}\n\n")

    def log(self, message, color="", strip_colors=True):
        """Log to both console and file"""
        # Print to console with colors
        print(f"{color}{message}{Colors.RESET if color else ''}")

        # Write to file without colors
        if strip_colors:
            clean_message = message
        else:
            clean_message = message

        with open(self.filename, 'a', encoding='utf-8') as f:
            f.write(clean_message + '\n')

logger = Logger(OUTPUT_FILE)

def print_test_header(test_name: str):
    """Print formatted test header"""
    header = f"\n{'='*70}\n{test_name}\n{'='*70}"
    logger.log(header, Colors.BLUE + Colors.BOLD)

def validate_response_structure(data: Dict[str, Any]) -> tuple[bool, str]:
    """Validate the response structure matches API specification"""

    # Check top-level fields
    required_fields = ['flash_response', 'pro_response', 'comparison']
    for field in required_fields:
        if field not in data:
            return False, f"Missing required field: '{field}'"

    # Check comparison object
    comparison = data.get('comparison', {})
    comparison_fields = ['flash_latency_ms', 'pro_latency_ms', 'summary']
    for field in comparison_fields:
        if field not in comparison:
            return False, f"Missing field in comparison: '{field}'"

    # Validate data types
    if not isinstance(data['flash_response'], str):
        return False, "flash_response must be a string"

    if not isinstance(data['pro_response'], str):
        return False, "pro_response must be a string"

    if not isinstance(comparison['flash_latency_ms'], (int, float)):
        return False, "flash_latency_ms must be a number"

    if not isinstance(comparison['pro_latency_ms'], (int, float)):
        return False, "pro_latency_ms must be a number"

    if not isinstance(comparison['summary'], str):
        return False, "summary must be a string"

    # Check that responses are not empty
    if not data['flash_response'].strip():
        return False, "flash_response cannot be empty"

    if not data['pro_response'].strip():
        return False, "pro_response cannot be empty"

    if not comparison['summary'].strip():
        return False, "comparison summary cannot be empty"

    # Check latency values are positive
    if comparison['flash_latency_ms'] < 0:
        return False, "flash_latency_ms must be positive"

    if comparison['pro_latency_ms'] < 0:
        return False, "pro_latency_ms must be positive"

    return True, "Valid response structure"

def validate_llm_response_quality(payload: Dict[str, Any], data: Dict[str, Any]) -> tuple[bool, list]:
    """Validate LLM response quality - basic checks"""
    issues = []

    destination = payload.get('destination', '').lower()
    preferences = payload.get('preferences', '').lower()

    flash_response = data.get('flash_response', '').lower()
    pro_response = data.get('pro_response', '').lower()

    # Check if destination is mentioned in responses
    destination_keywords = destination.split(',')[0].strip().lower()  # Extract main destination
    if destination_keywords and destination_keywords not in flash_response:
        issues.append(f"Flash response may not mention destination: {destination}")

    if destination_keywords and destination_keywords not in pro_response:
        issues.append(f"Pro response may not mention destination: {destination}")

    # Check minimum response length (should be substantive)
    if len(data.get('flash_response', '')) < 50:
        issues.append("Flash response too short (< 50 chars)")

    if len(data.get('pro_response', '')) < 50:
        issues.append("Pro response too short (< 50 chars)")

    # Check comparison makes sense
    comparison = data.get('comparison', {})
    summary = comparison.get('summary', '').lower()

    if 'flash' not in summary and 'pro' not in summary:
        issues.append("Comparison summary should mention both Flash and Pro models")

    return len(issues) == 0, issues

def test_endpoint(test_name: str, payload: Dict[str, Any], should_pass: bool = True) -> bool:
    """Test a single endpoint with given payload"""

    print_test_header(test_name)

    logger.log(f"\nPayload:", Colors.BOLD)
    payload_str = json.dumps(payload, indent=2)
    logger.log(payload_str)

    try:
        response = requests.post(
            f"{BASE_URL}{ENDPOINT}",
            json=payload,
            timeout=300
        )

        logger.log(f"\nStatus Code: {response.status_code}", Colors.BOLD)

        if response.status_code == 200:
            try:
                data = response.json()
                logger.log(f"\nFull Response:", Colors.BOLD)
                response_str = json.dumps(data, indent=2)
                logger.log(response_str)

                # Log individual responses
                logger.log(f"\n--- Flash Response ---", Colors.BOLD)
                logger.log(data['flash_response'])

                logger.log(f"\n--- Pro Response ---", Colors.BOLD)
                logger.log(data['pro_response'])

                logger.log(f"\n--- Comparison ---", Colors.BOLD)
                logger.log(json.dumps(data['comparison'], indent=2))

                # Validate response structure
                is_valid, message = validate_response_structure(data)

                if not is_valid and should_pass:
                    logger.log(f"\n[FAILED] - {message}", Colors.RED)
                    return False

                # Validate LLM response quality
                if is_valid and should_pass:
                    quality_valid, quality_issues = validate_llm_response_quality(payload, data)
                    if quality_issues:
                        logger.log(f"\n[WARNING] Quality Issues Detected:", Colors.YELLOW)
                        for issue in quality_issues:
                            logger.log(f"   - {issue}", Colors.YELLOW)

                if is_valid and should_pass:
                    comparison = data['comparison']
                    result_msg = f"\n[PASSED] - {message}\n   Flash Latency: {comparison['flash_latency_ms']:.2f}ms\n   Pro Latency: {comparison['pro_latency_ms']:.2f}ms"
                    logger.log(result_msg, Colors.GREEN)
                    return True
                elif not is_valid and should_pass:
                    logger.log(f"\n[FAILED] - {message}", Colors.RED)
                    return False
                else:
                    logger.log(f"\n[PASSED] - Expected failure, got: {message}", Colors.GREEN)
                    return True

            except json.JSONDecodeError:
                logger.log(f"\n[FAILED] - Invalid JSON response", Colors.RED)
                logger.log(f"Response: {response.text[:200]}")
                return False

        elif response.status_code == 422:
            logger.log(f"\n[WARNING] Validation Error:", Colors.YELLOW)
            try:
                error_str = json.dumps(response.json(), indent=2)
                logger.log(error_str)
            except:
                logger.log(response.text)

            if not should_pass:
                logger.log(f"\n[PASSED] - Expected validation error", Colors.GREEN)
                return True
            else:
                logger.log(f"\n[FAILED] - Unexpected validation error", Colors.RED)
                return False

        else:
            logger.log(f"\n[FAILED] - Unexpected status code: {response.status_code}", Colors.RED)
            logger.log(f"Response: {response.text[:200]}")
            return False

    except requests.exceptions.ConnectionError:
        error_msg = f"\n[FAILED] - Could not connect to {BASE_URL}\n   Make sure your API server is running on {BASE_URL}"
        logger.log(error_msg, Colors.RED)
        return False

    except requests.exceptions.Timeout:
        logger.log(f"\n[FAILED] - Request timed out", Colors.RED)
        return False

    except Exception as e:
        logger.log(f"\n[FAILED] - Unexpected error: {str(e)}", Colors.RED)
        return False

def main():
    """Run all test cases"""

    header = f"\n{'='*70}\nTravel Assistant API - Test Suite\n{'='*70}\n"
    logger.log(header, Colors.BOLD + Colors.BLUE)
    logger.log(f"Testing endpoint: {BASE_URL}{ENDPOINT}\n", Colors.BOLD)
    logger.log(f"Logging results to: {OUTPUT_FILE}\n", Colors.BOLD)

    # Define test cases
    test_cases = [
        {
            "name": "Test 1: Tokyo Trip - Valid Request",
            "payload": {
                "destination": "Tokyo, Japan",
                "travel_dates": "May 10 - May 20, 2025",
                "preferences": "I love sushi, anime, and traditional temples"
            },
            "should_pass": True
        },
        {
            "name": "Test 2: Paris Trip - Valid Request",
            "payload": {
                "destination": "Paris, France",
                "travel_dates": "June 1 - June 10, 2025",
                "preferences": "Art museums, French cuisine, romantic spots"
            },
            "should_pass": True
        },
        {
            "name": "Test 3: Adventure Trip - Valid Request",
            "payload": {
                "destination": "Queenstown, New Zealand",
                "travel_dates": "July 15 - July 25, 2025",
                "preferences": "Adventure sports, hiking, nature photography"
            },
            "should_pass": True
        },
        {
            "name": "Test 4: Beach Vacation - Valid Request",
            "payload": {
                "destination": "Maldives",
                "travel_dates": "December 1 - December 10, 2025",
                "preferences": "Relaxation, snorkeling, luxury resorts"
            },
            "should_pass": True
        },
        {
            "name": "Test 5: Missing Field - Invalid Request",
            "payload": {
                "destination": "London, UK",
                "travel_dates": "August 1 - August 7, 2025"
                # Missing 'preferences' field
            },
            "should_pass": False
        }
    ]

    # Run tests with rate limit protection
    results = []
    for i, test in enumerate(test_cases):  # ✅ CHANGED: Added enumerate
        result = test_endpoint(
            test["name"],
            test["payload"],
            test["should_pass"]
        )
        results.append(result)
        
        # ✅ ADDED: Wait between tests to avoid rate limits
        if i < len(test_cases) - 1:  # Don't wait after the last test
            logger.log(f"\n⏳ Waiting 15 seconds to respect API rate limits...\n", Colors.YELLOW)
            time.sleep(15)

    # Print summary
    summary_header = f"\n{'='*70}\nTest Summary\n{'='*70}\n"
    logger.log(summary_header, Colors.BOLD + Colors.BLUE)

    passed = sum(results)
    total = len(results)

    logger.log(f"Total Tests: {total}")
    logger.log(f"Passed: {passed}", Colors.GREEN)
    logger.log(f"Failed: {total - passed}", Colors.RED)
    logger.log(f"Success Rate: {(passed/total)*100:.1f}%")

    warning = f"\n[NOTE] Additional hidden testcases will be used for final evaluation!\n   Make sure your implementation is robust and handles edge cases.\n"
    logger.log(warning, Colors.YELLOW + Colors.BOLD)

    logger.log(f"\nFull test results saved to: {OUTPUT_FILE}\n", Colors.BOLD)

    # Exit with appropriate code
    if passed == total:
        logger.log(f"All tests passed!\n", Colors.GREEN + Colors.BOLD)
        sys.exit(0)
    else:
        logger.log(f"Some tests failed. Please fix the issues.\n", Colors.RED + Colors.BOLD)
        sys.exit(1)

if __name__ == "__main__":
    main()
