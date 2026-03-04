#!/usr/bin/env python3
"""
API Test Script for PSBET Arena
Tests all backend endpoints to ensure they're working correctly
"""
import requests
import json
from typing import Dict, Optional
import sys

# Configuration
BASE_URL = "http://localhost:8000"
API_URL = f"{BASE_URL}/api"

# Test credentials (from seed data)
TEST_USERS = {
    "admin": {"email": "admin@psbet.com", "password": "password123"},
    "player1": {"email": "player1@example.com", "password": "password123"},
    "player2": {"email": "player2@example.com", "password": "password123"},
}

# Colors for output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

def print_success(message: str):
    print(f"{Colors.GREEN}✓ {message}{Colors.END}")

def print_error(message: str):
    print(f"{Colors.RED}✗ {message}{Colors.END}")

def print_info(message: str):
    print(f"{Colors.BLUE}ℹ {message}{Colors.END}")

def print_warning(message: str):
    print(f"{Colors.YELLOW}⚠ {message}{Colors.END}")

# Test state
tokens: Dict[str, str] = {}
test_data: Dict[str, any] = {}

def test_health_check():
    """Test health check endpoint"""
    print_info("Testing health check...")
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            data = response.json()
            print_success(f"Health check passed: {data}")
            return True
        else:
            print_error(f"Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Health check error: {e}")
        return False

def test_api_info():
    """Test API info endpoint"""
    print_info("Testing API info...")
    try:
        response = requests.get(f"{API_URL}/info")
        if response.status_code == 200:
            data = response.json()
            print_success(f"API info: {data['name']} v{data['version']}")
            return True
        else:
            print_error(f"API info failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"API info error: {e}")
        return False

def test_login(user_key: str):
    """Test user login"""
    print_info(f"Testing login for {user_key}...")
    try:
        user = TEST_USERS[user_key]
        response = requests.post(
            f"{API_URL}/auth/login",
            json={"email": user["email"], "password": user["password"]}
        )
        if response.status_code == 200:
            data = response.json()
            tokens[user_key] = data["access_token"]
            print_success(f"Login successful for {user_key}")
            return True
        else:
            print_error(f"Login failed for {user_key}: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print_error(f"Login error for {user_key}: {e}")
        return False

def get_headers(user_key: str) -> Dict[str, str]:
    """Get authorization headers for a user"""
    return {"Authorization": f"Bearer {tokens.get(user_key, '')}"}

def test_get_current_user(user_key: str):
    """Test get current user endpoint"""
    print_info(f"Testing get current user for {user_key}...")
    try:
        response = requests.get(
            f"{API_URL}/auth/me",
            headers=get_headers(user_key)
        )
        if response.status_code == 200:
            data = response.json()
            test_data[f"{user_key}_id"] = data["id"]
            print_success(f"Got user info: {data['username']} (ID: {data['id']})")
            return True
        else:
            print_error(f"Get current user failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Get current user error: {e}")
        return False

def test_get_matches():
    """Test get matches endpoint"""
    print_info("Testing get matches...")
    try:
        response = requests.get(f"{API_URL}/matches")
        if response.status_code == 200:
            data = response.json()
            print_success(f"Got {len(data)} matches")
            if len(data) > 0:
                test_data["match_id"] = data[0]["id"]
            return True
        else:
            print_error(f"Get matches failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Get matches error: {e}")
        return False

def test_get_my_matches(user_key: str):
    """Test get my matches endpoint"""
    print_info(f"Testing get my matches for {user_key}...")
    try:
        response = requests.get(
            f"{API_URL}/my/matches",
            headers=get_headers(user_key)
        )
        if response.status_code == 200:
            data = response.json()
            print_success(f"Got {len(data)} matches for {user_key}")
            return True
        else:
            print_error(f"Get my matches failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Get my matches error: {e}")
        return False

def test_get_tournaments():
    """Test get tournaments endpoint"""
    print_info("Testing get tournaments...")
    try:
        response = requests.get(f"{API_URL}/tournaments")
        if response.status_code == 200:
            data = response.json()
            print_success(f"Got {len(data)} tournaments")
            if len(data) > 0:
                test_data["tournament_id"] = data[0]["id"]
            return True
        else:
            print_error(f"Get tournaments failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Get tournaments error: {e}")
        return False

def test_get_wallet_packages():
    """Test get wallet packages endpoint"""
    print_info("Testing get wallet packages...")
    try:
        response = requests.get(f"{API_URL}/wallet/packages")
        if response.status_code == 200:
            data = response.json()
            print_success(f"Got {len(data)} wallet packages")
            return True
        else:
            print_error(f"Get wallet packages failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Get wallet packages error: {e}")
        return False

def test_get_disputes(user_key: str):
    """Test get disputes endpoint"""
    print_info(f"Testing get disputes for {user_key}...")
    try:
        response = requests.get(
            f"{API_URL}/disputes",
            headers=get_headers(user_key)
        )
        if response.status_code == 200:
            data = response.json()
            print_success(f"Got {len(data)} disputes for {user_key}")
            if len(data) > 0:
                test_data["dispute_id"] = data[0]["id"]
            return True
        else:
            print_error(f"Get disputes failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Get disputes error: {e}")
        return False

def test_missing_endpoints():
    """Test endpoints that are missing in backend"""
    print_info("Testing missing endpoints (expected to fail)...")

    missing = []

    # Test /api/games
    try:
        response = requests.get(f"{API_URL}/games")
        if response.status_code == 404:
            print_warning("GET /api/games - NOT IMPLEMENTED (404)")
            missing.append("/api/games")
    except Exception:
        pass

    # Test /api/stats
    try:
        response = requests.get(f"{API_URL}/stats")
        if response.status_code == 404:
            print_warning("GET /api/stats - NOT IMPLEMENTED (404)")
            missing.append("/api/stats")
    except Exception:
        pass

    # Test /api/leaderboard
    try:
        response = requests.get(f"{API_URL}/leaderboard")
        if response.status_code == 404:
            print_warning("GET /api/leaderboard - NOT IMPLEMENTED (404)")
            missing.append("/api/leaderboard")
    except Exception:
        pass

    # Test /api/profile
    try:
        response = requests.put(
            f"{API_URL}/profile",
            headers=get_headers("player1")
        )
        if response.status_code == 404:
            print_warning("PUT /api/profile - NOT IMPLEMENTED (404)")
            missing.append("/api/profile")
    except Exception:
        pass

    # Test /api/wallet/transactions
    try:
        response = requests.get(
            f"{API_URL}/wallet/transactions",
            headers=get_headers("player1")
        )
        if response.status_code == 404:
            print_warning("GET /api/wallet/transactions - NOT IMPLEMENTED (404)")
            missing.append("/api/wallet/transactions")
    except Exception:
        pass

    return missing

def test_get_games():
    """Test GET /api/games endpoint"""
    print_info("Testing GET /api/games...")
    try:
        response = requests.get(f"{API_URL}/games")
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list) and len(data) > 0:
                print_success(f"GET /api/games - {len(data)} games returned")
                return True
            else:
                print_error("GET /api/games - Empty or invalid response")
                return False
        else:
            print_error(f"GET /api/games - Status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"GET /api/games - Exception: {str(e)}")
        return False

def test_get_stats():
    """Test GET /api/stats endpoint"""
    print_info("Testing GET /api/stats...")
    try:
        response = requests.get(f"{API_URL}/stats")
        if response.status_code == 200:
            data = response.json()
            required_fields = ["total_users", "total_matches", "active_matches", "total_tournaments"]
            if all(field in data for field in required_fields):
                print_success(f"GET /api/stats - {data}")
                return True
            else:
                print_error("GET /api/stats - Missing required fields")
                return False
        else:
            print_error(f"GET /api/stats - Status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"GET /api/stats - Exception: {str(e)}")
        return False

def test_get_leaderboard():
    """Test GET /api/leaderboard endpoint"""
    print_info("Testing GET /api/leaderboard...")
    try:
        response = requests.get(f"{API_URL}/leaderboard")
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list):
                print_success(f"GET /api/leaderboard - {len(data)} entries returned")
                return True
            else:
                print_error("GET /api/leaderboard - Invalid response format")
                return False
        else:
            print_error(f"GET /api/leaderboard - Status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"GET /api/leaderboard - Exception: {str(e)}")
        return False

def test_update_profile(user_key: str):
    """Test PUT /api/profile endpoint"""
    print_info(f"Testing PUT /api/profile for {user_key}...")
    try:
        response = requests.put(
            f"{API_URL}/auth/profile",
            headers=get_headers(user_key),
            params={"psn_id": "test_psn_id_123"}
        )
        if response.status_code == 200:
            data = response.json()
            if "id" in data and "username" in data:
                print_success(f"PUT /api/auth/profile - Profile updated for {user_key}")
                return True
            else:
                print_error("PUT /api/auth/profile - Invalid response format")
                return False
        else:
            print_error(f"PUT /api/auth/profile - Status {response.status_code}: {response.text}")
            return False
    except Exception as e:
        print_error(f"PUT /api/auth/profile - Exception: {str(e)}")
        return False

def test_get_wallet_transactions(user_key: str):
    """Test GET /api/wallet/transactions endpoint"""
    print_info(f"Testing GET /api/wallet/transactions for {user_key}...")
    try:
        response = requests.get(
            f"{API_URL}/wallet/transactions",
            headers=get_headers(user_key)
        )
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list):
                print_success(f"GET /api/wallet/transactions - {len(data)} transactions returned")
                return True
            else:
                print_error("GET /api/wallet/transactions - Invalid response format")
                return False
        else:
            print_error(f"GET /api/wallet/transactions - Status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"GET /api/wallet/transactions - Exception: {str(e)}")
        return False

def run_all_tests():
    """Run all API tests"""
    print("\n" + "="*60)
    print("PSBET Arena API Test Suite")
    print("="*60 + "\n")

    results = {
        "passed": 0,
        "failed": 0,
        "warnings": 0
    }

    # Basic tests
    print("\n--- Basic Endpoints ---")
    if test_health_check():
        results["passed"] += 1
    else:
        results["failed"] += 1

    if test_api_info():
        results["passed"] += 1
    else:
        results["failed"] += 1

    # Authentication tests
    print("\n--- Authentication ---")
    for user_key in ["player1", "player2"]:
        if test_login(user_key):
            results["passed"] += 1
        else:
            results["failed"] += 1

    for user_key in ["player1", "player2"]:
        if test_get_current_user(user_key):
            results["passed"] += 1
        else:
            results["failed"] += 1

    # Match tests
    print("\n--- Matches ---")
    if test_get_matches():
        results["passed"] += 1
    else:
        results["failed"] += 1

    if test_get_my_matches("player1"):
        results["passed"] += 1
    else:
        results["failed"] += 1

    # Tournament tests
    print("\n--- Tournaments ---")
    if test_get_tournaments():
        results["passed"] += 1
    else:
        results["failed"] += 1

    # Wallet tests
    print("\n--- Wallet ---")
    if test_get_wallet_packages():
        results["passed"] += 1
    else:
        results["failed"] += 1

    # Dispute tests
    print("\n--- Disputes ---")
    if test_get_disputes("player1"):
        results["passed"] += 1
    else:
        results["failed"] += 1

    # New endpoints tests
    print("\n--- Games ---")
    if test_get_games():
        results["passed"] += 1
    else:
        results["failed"] += 1

    print("\n--- Stats ---")
    if test_get_stats():
        results["passed"] += 1
    else:
        results["failed"] += 1

    print("\n--- Leaderboard ---")
    if test_get_leaderboard():
        results["passed"] += 1
    else:
        results["failed"] += 1

    print("\n--- Profile ---")
    if test_update_profile("player1"):
        results["passed"] += 1
    else:
        results["failed"] += 1

    print("\n--- Wallet Transactions ---")
    if test_get_wallet_transactions("player1"):
        results["passed"] += 1
    else:
        results["failed"] += 1

    # Summary
    print("\n" + "="*60)
    print("Test Summary")
    print("="*60)
    print(f"{Colors.GREEN}Passed: {results['passed']}{Colors.END}")
    print(f"{Colors.RED}Failed: {results['failed']}{Colors.END}")

    print("\n" + "="*60 + "\n")

    return results["failed"] == 0

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)

