#!/usr/bin/env python3

import requests
import sys
from datetime import datetime
import json
import uuid

class PSBetAPITester:
    def __init__(self, base_url="https://tournament-bracket.preview.emergentagent.com"):
        self.base_url = base_url
        self.token = None
        self.user_id = None
        self.admin_token = None
        self.tests_run = 0
        self.tests_passed = 0
        self.failed_tests = []
        self.match_id = None
        self.second_user_token = None
        self.second_user_id = None

    def log_result(self, test_name, success, message="", expected_status=None, actual_status=None):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {test_name}: PASSED - {message}")
        else:
            self.failed_tests.append({
                "test": test_name,
                "message": message,
                "expected_status": expected_status,
                "actual_status": actual_status
            })
            print(f"❌ {test_name}: FAILED - {message}")

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.base_url}/api/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        if self.token:
            test_headers['Authorization'] = f'Bearer {self.token}'
        if headers:
            test_headers.update(headers)

        print(f"\n🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=test_headers, timeout=10)

            success = response.status_code == expected_status
            message = f"Status: {response.status_code}"
            
            if success:
                try:
                    json_response = response.json()
                    self.log_result(name, True, message)
                    return True, json_response
                except:
                    self.log_result(name, True, f"{message} (no JSON response)")
                    return True, {}
            else:
                try:
                    error_detail = response.json().get('detail', 'Unknown error')
                    self.log_result(name, False, f"{message} - {error_detail}", expected_status, response.status_code)
                except:
                    self.log_result(name, False, f"{message} - Response: {response.text[:200]}", expected_status, response.status_code)
                return False, {}

        except Exception as e:
            self.log_result(name, False, f"Exception: {str(e)}")
            return False, {}

    def test_platform_stats(self):
        """Test platform stats endpoint"""
        return self.run_test("Platform Stats", "GET", "stats", 200)

    def test_games_list(self):
        """Test games list endpoint - should return exactly 32 PlayStation games"""
        success, response = self.run_test("Games List", "GET", "games", 200)
        if success:
            games_count = len(response)
            if games_count == 32:
                self.log_result("Games Count Verification", True, f"Correct - {games_count} PlayStation games returned")
                return True
            else:
                self.log_result("Games Count Verification", False, f"Expected 32 games, got {games_count}")
                return False
        return False

    def test_register(self, username, email, password):
        """Test user registration"""
        success, response = self.run_test(
            "User Registration",
            "POST",
            "auth/register",
            200,
            data={
                "username": username,
                "email": email,
                "password": password,
                "psn_id": "test_psn_id"
            }
        )
        if success and 'access_token' in response:
            self.token = response['access_token']
            self.user_id = response['user']['id']
        return success

    def test_login(self, email, password):
        """Test user login"""
        success, response = self.run_test(
            "User Login",
            "POST",
            "auth/login",
            200,
            data={
                "email": email,
                "password": password
            }
        )
        if success and 'access_token' in response:
            self.token = response['access_token']
            self.user_id = response['user']['id']
        return success

    def test_get_profile(self):
        """Test getting user profile"""
        return self.run_test("Get User Profile", "GET", "auth/me", 200)

    def test_create_match(self):
        """Test creating a match and store match_id for later tests"""
        success, response = self.run_test(
            "Create Match",
            "POST",
            "matches",
            200,
            data={
                "game_id": "fc25",  # Using a game from the 32 games list
                "bet_amount": 10.0,
                "match_type": "1v1",
                "description": "Test match for winner verification"
            }
        )
        if success and 'id' in response:
            self.match_id = response['id']
            self.log_result("Match ID Stored", True, f"Match created with ID: {self.match_id[:8]}")
        return success

    def test_get_matches(self):
        """Test getting matches list"""
        return self.run_test("Get Matches", "GET", "matches", 200)

    def test_get_my_matches(self):
        """Test getting my matches"""
        return self.run_test("Get My Matches", "GET", "my/matches", 200)

    def test_tournaments(self):
        """Test tournaments endpoints"""
        success1, _ = self.run_test("Get Tournaments", "GET", "tournaments", 200)
        
        # Try to create a tournament
        success2, response = self.run_test(
            "Create Tournament",
            "POST",
            "tournaments",
            200,
            data={
                "name": "Test Tournament",
                "game_id": "fifa24",
                "entry_fee": 5.0,
                "max_participants": 8,
                "description": "Test tournament"
            }
        )
        return success1 and success2

    def test_leaderboard(self):
        """Test leaderboard endpoint"""
        return self.run_test("Get Leaderboard", "GET", "leaderboard", 200)

    def test_wallet_endpoints(self):
        """Test wallet-related endpoints"""
        success1, _ = self.run_test("Get Deposit Packages", "GET", "wallet/packages", 200)
        success2, _ = self.run_test("Get Transactions", "GET", "wallet/transactions", 200)
        return success1 and success2

    def test_update_profile(self):
        """Test profile update"""
        return self.run_test(
            "Update Profile",
            "PUT",
            "profile",
            200,
            data={"psn_id": "updated_psn_id"}
        )

    def test_admin_login(self):
        """Test admin login with correct secret"""
        success, response = self.run_test(
            "Admin Login",
            "POST",
            "admin/login",
            200,
            data={"secret": "psbet_admin_secret_2026"}
        )
        if success and 'access_token' in response:
            self.admin_token = response['access_token']
            self.log_result("Admin Token Stored", True, "Admin logged in successfully")
        return success

    def test_admin_stats(self):
        """Test admin stats endpoint"""
        if not self.admin_token:
            self.log_result("Admin Stats", False, "No admin token available")
            return False
            
        return self.run_test(
            "Admin Stats", 
            "GET", 
            "admin/stats", 
            200,
            headers={"Authorization": f"Bearer {self.admin_token}"}
        )

    def test_admin_disputes(self):
        """Test admin disputes endpoint"""
        if not self.admin_token:
            self.log_result("Admin Disputes", False, "No admin token available")
            return False
            
        return self.run_test(
            "Admin Disputes", 
            "GET", 
            "admin/disputes", 
            200,
            headers={"Authorization": f"Bearer {self.admin_token}"}
        )

    def test_admin_users(self):
        """Test admin users endpoint"""
        if not self.admin_token:
            self.log_result("Admin Users", False, "No admin token available")
            return False
            
        return self.run_test(
            "Admin Users", 
            "GET", 
            "admin/users", 
            200,
            headers={"Authorization": f"Bearer {self.admin_token}"}
        )

    def test_admin_earnings(self):
        """Test admin earnings endpoint"""
        if not self.admin_token:
            self.log_result("Admin Earnings", False, "No admin token available")
            return False
            
        return self.run_test(
            "Admin Earnings", 
            "GET", 
            "admin/earnings", 
            200,
            headers={"Authorization": f"Bearer {self.admin_token}"}
        )

    def register_second_user(self):
        """Register a second user for match testing"""
        timestamp = datetime.now().strftime('%H%M%S') + "_2"
        success, response = self.run_test(
            "Second User Registration",
            "POST",
            "auth/register",
            200,
            data={
                "username": f"testuser2_{timestamp}",
                "email": f"test2_{timestamp}@example.com",
                "password": "TestPass123!",
                "psn_id": "test_psn_id_2"
            }
        )
        if success and 'access_token' in response:
            self.second_user_token = response['access_token']
            self.second_user_id = response['user']['id']
            self.log_result("Second User Setup", True, "Second user registered successfully")
        return success

    def test_join_match(self):
        """Test joining a match with second user"""
        if not self.match_id or not self.second_user_token:
            self.log_result("Join Match", False, "No match ID or second user token available")
            return False
            
        return self.run_test(
            "Join Match",
            "POST",
            f"matches/{self.match_id}/join",
            200,
            headers={"Authorization": f"Bearer {self.second_user_token}"}
        )

    def test_submit_result_winner_verification(self):
        """Test the new winner verification system"""
        if not self.match_id:
            self.log_result("Submit Result", False, "No match ID available")
            return False

        # First user submits result claiming they won
        success1, response1 = self.run_test(
            "Submit Result - User 1",
            "POST",
            f"matches/{self.match_id}/submit-result",
            200,
            data={
                "reported_winner": "self",
                "proof_description": "Screenshot shows I won the match"
            }
        )

        if success1:
            self.log_result("Winner Verification Step 1", True, "First user submitted result")
        
        # Second user submits result claiming they won (disagreement scenario)
        success2, response2 = self.run_test(
            "Submit Result - User 2 (Disagreement)",
            "POST",
            f"matches/{self.match_id}/submit-result",
            200,
            data={
                "reported_winner": "self",
                "proof_description": "Screenshot shows I actually won"
            },
            headers={"Authorization": f"Bearer {self.second_user_token}"}
        )

        if success2:
            # Check if dispute was automatically created
            if "dispute" in response2.get("message", "").lower():
                self.log_result("Winner Verification - Dispute Creation", True, "Automatic dispute created on disagreement")
                return True
            else:
                self.log_result("Winner Verification - Dispute Creation", False, "Expected dispute creation on disagreement")
                return False
        
        return False

    def test_wallet_deposit_redirect(self):
        """Test wallet deposit creates Stripe redirect"""
        success, response = self.run_test(
            "Wallet Deposit",
            "POST",
            "wallet/deposit",
            200,
            data={
                "package_id": "small",
                "origin_url": "https://tournament-bracket.preview.emergentagent.com",
                "payment_method": "card"
            }
        )
        
        if success and 'url' in response:
            if 'stripe' in response['url'].lower() or 'checkout' in response['url']:
                self.log_result("Stripe Redirect", True, "Deposit correctly redirects to Stripe checkout")
                return True
            else:
                self.log_result("Stripe Redirect", False, f"Expected Stripe URL, got: {response['url']}")
                return False
        return False

    # ============ CRYPTO INTEGRATION TESTS ============
    
    def test_crypto_currencies_endpoint(self):
        """Test crypto currencies API returns USDT and USDC"""
        success, response = self.run_test(
            "Get Supported Cryptocurrencies",
            "GET",
            "crypto/currencies",
            200
        )
        
        if success:
            currencies = response.get('currencies', [])
            is_mock = response.get('is_mock_mode', False)
            currency_ids = [c.get('id') for c in currencies]
            
            if 'usdt_trc20' in currency_ids and 'usdc_bep20' in currency_ids:
                self.log_result("Crypto Currencies Check", True, f"USDT & USDC supported, mock mode: {is_mock}")
                return True
            else:
                self.log_result("Crypto Currencies Check", False, f"Missing USDT/USDC. Found: {currency_ids}")
                return False
        return success

    def test_crypto_deposit_creation(self):
        """Test creating crypto deposit with unique wallet address"""
        success, response = self.run_test(
            "Create Crypto Deposit",
            "POST",
            "crypto/deposit",
            200,
            data={
                "amount": 10.0,
                "currency": "usdt_trc20"
            }
        )
        
        if success:
            deposit_id = response.get('deposit_id')
            wallet_address = response.get('wallet_address')
            is_mock = response.get('is_mock', False)
            
            if deposit_id and wallet_address:
                self.log_result("Crypto Deposit Creation", True, f"Unique address generated, mock: {is_mock}")
                # Store for simulation test
                self.crypto_deposit_id = deposit_id
                return True
            else:
                self.log_result("Crypto Deposit Creation", False, "Missing deposit ID or wallet address")
                return False
        return success

    def test_simulate_crypto_payment(self):
        """Test simulating crypto payment in mock mode"""
        if not hasattr(self, 'crypto_deposit_id'):
            self.log_result("Simulate Crypto Payment", False, "No deposit ID available")
            return False
            
        success, response = self.run_test(
            "Simulate Crypto Payment",
            "POST",
            f"crypto/deposit/{self.crypto_deposit_id}/simulate-payment",
            200
        )
        
        if success:
            message = response.get('message', '')
            new_balance = response.get('new_balance', 0)
            self.log_result("Simulate Payment", True, f"Payment simulated, new balance: ${new_balance}")
            return True
        return success

    def test_crypto_withdrawal_request(self):
        """Test creating crypto withdrawal request"""
        success, response = self.run_test(
            "Create Crypto Withdrawal",
            "POST",
            "crypto/withdraw",
            200,
            data={
                "amount": 5.0,
                "currency": "usdt_trc20",
                "wallet_address": "TMockWalletAddress123456789ABC"
            }
        )
        
        if success:
            withdrawal_id = response.get('withdrawal_id')
            if withdrawal_id:
                self.log_result("Crypto Withdrawal Request", True, "Withdrawal request created")
                self.crypto_withdrawal_id = withdrawal_id
                return True
            else:
                self.log_result("Crypto Withdrawal Request", False, "No withdrawal ID returned")
                return False
        return success

    def test_admin_crypto_withdrawals(self):
        """Test admin can see pending withdrawals"""
        if not self.admin_token:
            self.log_result("Admin Crypto Withdrawals", False, "No admin token available")
            return False
            
        success, response = self.run_test(
            "Admin Get Pending Withdrawals",
            "GET",
            "admin/crypto/withdrawals",
            200,
            headers={"Authorization": f"Bearer {self.admin_token}"}
        )
        
        if success:
            withdrawals = response if isinstance(response, list) else []
            pending_count = len([w for w in withdrawals if w.get('status') == 'pending'])
            self.log_result("Admin Withdrawals", True, f"Found {len(withdrawals)} withdrawals, {pending_count} pending")
            return True
        return success

    def test_crypto_deposit_history(self):
        """Test getting crypto deposit history"""
        success, response = self.run_test(
            "Get Crypto Deposits History",
            "GET", 
            "crypto/deposits",
            200
        )
        
        if success:
            deposits = response if isinstance(response, list) else []
            self.log_result("Crypto Deposit History", True, f"Found {len(deposits)} crypto deposits")
            return True
        return success

    def test_crypto_withdrawals_history(self):
        """Test getting crypto withdrawals history"""
        success, response = self.run_test(
            "Get Crypto Withdrawals History",
            "GET",
            "crypto/withdrawals", 
            200
        )
        
        if success:
            withdrawals = response if isinstance(response, list) else []
            self.log_result("Crypto Withdrawal History", True, f"Found {len(withdrawals)} crypto withdrawals")
            return True
        return success

def main():
    """Main test function"""
    print("=" * 60)
    print("🎮 PS BET ARENA API TESTING")
    print("=" * 60)
    
    tester = PSBetAPITester()
    
    # Generate unique test user credentials
    timestamp = datetime.now().strftime('%H%M%S')
    test_username = f"testuser_{timestamp}"
    test_email = f"test_{timestamp}@example.com"
    test_password = "TestPass123!"
    
    # Test sequence
    tests = [
        ("Platform Stats", lambda: tester.test_platform_stats()),
        ("32 PlayStation Games Check", lambda: tester.test_games_list()),
        ("User Registration", lambda: tester.test_register(test_username, test_email, test_password)),
        ("User Profile", lambda: tester.test_get_profile()),
        ("Create Match Flow", lambda: tester.test_create_match()),
        ("Second User Setup", lambda: tester.register_second_user()),
        ("Join Match Flow", lambda: tester.test_join_match()),
        ("Submit Result Flow (Winner Verification)", lambda: tester.test_submit_result_winner_verification()),
        ("Get Matches", lambda: tester.test_get_matches()),
        ("Get My Matches", lambda: tester.test_get_my_matches()),
        ("Admin Login", lambda: tester.test_admin_login()),
        ("Admin Stats", lambda: tester.test_admin_stats()),
        ("Admin Disputes", lambda: tester.test_admin_disputes()),
        ("Admin Users", lambda: tester.test_admin_users()),
        ("Admin Earnings", lambda: tester.test_admin_earnings()),
        ("Wallet Deposit Stripe Redirect", lambda: tester.test_wallet_deposit_redirect()),
        ("Tournaments", lambda: tester.test_tournaments()),
        ("Leaderboard", lambda: tester.test_leaderboard()),
        ("Wallet Endpoints", lambda: tester.test_wallet_endpoints()),
        ("Update Profile", lambda: tester.test_update_profile()),
        # ============ CRYPTO INTEGRATION TESTS ============
        ("Crypto Currencies API", lambda: tester.test_crypto_currencies_endpoint()),
        ("Crypto Deposit Creation", lambda: tester.test_crypto_deposit_creation()),
        ("Simulate Crypto Payment", lambda: tester.test_simulate_crypto_payment()),
        ("Crypto Withdrawal Request", lambda: tester.test_crypto_withdrawal_request()),
        ("Admin Crypto Withdrawals", lambda: tester.test_admin_crypto_withdrawals()),
        ("Crypto Deposit History", lambda: tester.test_crypto_deposit_history()),
        ("Crypto Withdrawal History", lambda: tester.test_crypto_withdrawals_history()),
    ]
    
    # Run all tests
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            test_func()
        except Exception as e:
            tester.log_result(test_name, False, f"Exception during test: {str(e)}")
    
    # Print summary
    print("\n" + "="*60)
    print("📊 TEST SUMMARY")
    print("="*60)
    print(f"Total Tests: {tester.tests_run}")
    print(f"Passed: {tester.tests_passed}")
    print(f"Failed: {len(tester.failed_tests)}")
    print(f"Success Rate: {(tester.tests_passed/tester.tests_run*100):.1f}%" if tester.tests_run > 0 else "0%")
    
    if tester.failed_tests:
        print("\n❌ FAILED TESTS:")
        for failure in tester.failed_tests:
            print(f"  - {failure['test']}: {failure['message']}")
    
    # Return appropriate exit code
    return 0 if tester.tests_passed == tester.tests_run else 1

if __name__ == "__main__":
    sys.exit(main())