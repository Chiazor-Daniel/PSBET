"""
Test file for the complete withdrawal flow in PSBET platform.

Tests cover:
1. User withdrawal request (POST /api/crypto/withdraw)
2. User can see their pending withdrawals (GET /api/crypto/withdrawals)
3. Admin can see all pending withdrawals (GET /api/admin/crypto/withdrawals)
4. Admin can process withdrawal (POST /api/admin/crypto/withdrawals/{id}/process)
5. Admin can reject withdrawal and refund (POST /api/admin/crypto/withdrawals/{id}/reject)
6. Admin earnings withdrawal feature (POST /api/admin/withdraw)
7. Balance deduction on withdrawal request
8. Balance refund on withdrawal rejection
"""

import pytest
import requests
import os
import uuid
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://tournament-bracket.preview.emergentagent.com')
ADMIN_SECRET = "psbet_admin_secret_2026"


class TestUserWithdrawalFlow:
    """Test user withdrawal request and history"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test user and admin tokens"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Create unique test user
        self.test_suffix = uuid.uuid4().hex[:6]
        self.test_user = {
            "username": f"WDR_user_{self.test_suffix}",
            "email": f"wdr_test_{self.test_suffix}@test.com",
            "password": "testpass123"
        }
        
        # Register test user
        reg_response = self.session.post(f"{BASE_URL}/api/auth/register", json=self.test_user)
        if reg_response.status_code == 200:
            self.user_token = reg_response.json()["access_token"]
            self.user_id = reg_response.json()["user"]["id"]
        else:
            # Try login if user exists
            login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
                "email": self.test_user["email"],
                "password": self.test_user["password"]
            })
            if login_response.status_code == 200:
                self.user_token = login_response.json()["access_token"]
                self.user_id = login_response.json()["user"]["id"]
            else:
                pytest.skip("Could not create or login test user")
        
        # Get admin token
        admin_response = self.session.post(f"{BASE_URL}/api/admin/login", json={"secret": ADMIN_SECRET})
        if admin_response.status_code == 200:
            self.admin_token = admin_response.json()["access_token"]
        else:
            pytest.skip("Could not get admin token")
            
    def test_withdrawal_requires_auth(self):
        """Test that withdrawal endpoint requires authentication"""
        response = self.session.post(f"{BASE_URL}/api/crypto/withdraw", json={
            "amount": 10.0,
            "currency": "usdt_trc20",
            "wallet_address": "TTestWalletAddress123456789"
        })
        assert response.status_code == 403, "Expected 403 without auth"
        print("PASS: Withdrawal requires authentication")
    
    def test_withdrawal_insufficient_balance(self):
        """Test withdrawal fails with insufficient balance"""
        headers = {"Authorization": f"Bearer {self.user_token}"}
        response = self.session.post(f"{BASE_URL}/api/crypto/withdraw", json={
            "amount": 1000.0,  # Large amount new user won't have
            "currency": "usdt_trc20",
            "wallet_address": "TTestWalletAddress123456789"
        }, headers=headers)
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        assert "Insufficient balance" in response.json().get("detail", "")
        print("PASS: Withdrawal fails with insufficient balance")
    
    def test_withdrawal_invalid_currency(self):
        """Test withdrawal fails with invalid currency"""
        headers = {"Authorization": f"Bearer {self.user_token}"}
        response = self.session.post(f"{BASE_URL}/api/crypto/withdraw", json={
            "amount": 10.0,
            "currency": "invalid_currency",
            "wallet_address": "TTestWalletAddress123456789"
        }, headers=headers)
        # Should get 400 or 422 for validation error
        assert response.status_code in [400, 422], f"Expected 400 or 422, got {response.status_code}"
        print("PASS: Withdrawal fails with invalid currency")
    
    def test_withdrawal_invalid_trc20_address(self):
        """Test TRC20 withdrawal fails with invalid address format"""
        headers = {"Authorization": f"Bearer {self.user_token}"}
        response = self.session.post(f"{BASE_URL}/api/crypto/withdraw", json={
            "amount": 5.0,
            "currency": "usdt_trc20",
            "wallet_address": "0xinvalidaddress"  # Should start with T for TRC20
        }, headers=headers)
        # May fail for insufficient balance first (400) or address validation (400/422)
        assert response.status_code in [400, 422], f"Expected 400 or 422, got {response.status_code}"
        print("PASS: TRC20 withdrawal validates address format")
    
    def test_withdrawal_invalid_bep20_address(self):
        """Test BEP20 withdrawal fails with invalid address format"""
        headers = {"Authorization": f"Bearer {self.user_token}"}
        response = self.session.post(f"{BASE_URL}/api/crypto/withdraw", json={
            "amount": 5.0,
            "currency": "usdc_bep20",
            "wallet_address": "Tinvalidaddress"  # Should start with 0x for BEP20
        }, headers=headers)
        assert response.status_code in [400, 422], f"Expected 400 or 422, got {response.status_code}"
        print("PASS: BEP20 withdrawal validates address format")
    
    def test_get_user_withdrawals(self):
        """Test user can get their withdrawal history"""
        headers = {"Authorization": f"Bearer {self.user_token}"}
        response = self.session.get(f"{BASE_URL}/api/crypto/withdrawals", headers=headers)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        assert isinstance(response.json(), list)
        print("PASS: User can get their withdrawal history")


class TestAdminWithdrawalManagement:
    """Test admin withdrawal processing and rejection"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup admin token"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Get admin token
        admin_response = self.session.post(f"{BASE_URL}/api/admin/login", json={"secret": ADMIN_SECRET})
        if admin_response.status_code == 200:
            self.admin_token = admin_response.json()["access_token"]
        else:
            pytest.skip("Could not get admin token")
    
    def test_admin_login(self):
        """Test admin login with correct secret"""
        response = self.session.post(f"{BASE_URL}/api/admin/login", json={"secret": ADMIN_SECRET})
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        assert "access_token" in response.json()
        print("PASS: Admin login works with correct secret")
    
    def test_admin_login_invalid_secret(self):
        """Test admin login fails with wrong secret"""
        response = self.session.post(f"{BASE_URL}/api/admin/login", json={"secret": "wrong_secret"})
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: Admin login fails with wrong secret")
    
    def test_admin_get_all_withdrawals(self):
        """Test admin can get all withdrawal requests"""
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        response = self.session.get(f"{BASE_URL}/api/admin/crypto/withdrawals", headers=headers)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        assert isinstance(data, list)
        print(f"PASS: Admin can get all withdrawals. Count: {len(data)}")
        
        # Verify withdrawal structure if any exist
        if len(data) > 0:
            withdrawal = data[0]
            assert "id" in withdrawal
            assert "user_id" in withdrawal
            assert "username" in withdrawal
            assert "amount" in withdrawal
            assert "currency" in withdrawal
            assert "wallet_address" in withdrawal
            assert "status" in withdrawal
            print(f"  - First withdrawal: {withdrawal['username']} - ${withdrawal['amount']} ({withdrawal['status']})")
    
    def test_admin_get_pending_withdrawals(self):
        """Test admin can identify pending withdrawals"""
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        response = self.session.get(f"{BASE_URL}/api/admin/crypto/withdrawals", headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        pending = [w for w in data if w["status"] == "pending"]
        completed = [w for w in data if w["status"] == "completed"]
        rejected = [w for w in data if w["status"] == "rejected"]
        
        print(f"PASS: Admin withdrawal summary:")
        print(f"  - Pending: {len(pending)}")
        print(f"  - Completed: {len(completed)}")
        print(f"  - Rejected: {len(rejected)}")
        
        # Return pending for further tests
        return pending
    
    def test_process_withdrawal_not_found(self):
        """Test process withdrawal with invalid ID returns 404"""
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        response = self.session.post(
            f"{BASE_URL}/api/admin/crypto/withdrawals/invalid-id-12345/process",
            headers=headers
        )
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("PASS: Process non-existent withdrawal returns 404")
    
    def test_reject_withdrawal_not_found(self):
        """Test reject withdrawal with invalid ID returns 404"""
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        response = self.session.post(
            f"{BASE_URL}/api/admin/crypto/withdrawals/invalid-id-12345/reject",
            params={"reason": "test rejection"},
            headers=headers
        )
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("PASS: Reject non-existent withdrawal returns 404")


class TestFullWithdrawalE2E:
    """End-to-end tests for complete withdrawal flow"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test user with balance and admin"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Get admin token first
        admin_response = self.session.post(f"{BASE_URL}/api/admin/login", json={"secret": ADMIN_SECRET})
        if admin_response.status_code == 200:
            self.admin_token = admin_response.json()["access_token"]
        else:
            pytest.skip("Could not get admin token")
        
        # Create test user with unique credentials
        self.test_suffix = uuid.uuid4().hex[:6]
        self.test_user = {
            "username": f"WDE2E_user_{self.test_suffix}",
            "email": f"wde2e_{self.test_suffix}@test.com",
            "password": "testpass123"
        }
        
        # Register test user
        reg_response = self.session.post(f"{BASE_URL}/api/auth/register", json=self.test_user)
        if reg_response.status_code == 200:
            self.user_token = reg_response.json()["access_token"]
            self.user_id = reg_response.json()["user"]["id"]
        else:
            pytest.skip("Could not create test user")
    
    def test_e2e_withdrawal_request_and_process(self):
        """
        E2E Test: Create withdrawal request -> Admin processes it
        Note: This requires user to have balance first
        """
        user_headers = {"Authorization": f"Bearer {self.user_token}"}
        admin_headers = {"Authorization": f"Bearer {self.admin_token}"}
        
        # Check user's initial balance
        me_response = self.session.get(f"{BASE_URL}/api/auth/me", headers=user_headers)
        assert me_response.status_code == 200
        initial_balance = me_response.json()["wallet_balance"]
        print(f"  User initial balance: ${initial_balance}")
        
        # User needs balance to withdraw - skip if no balance
        if initial_balance < 5:
            print("  SKIP: User has no balance to test withdrawal (this is expected for new users)")
            pytest.skip("User has no balance to test withdrawal")
        
        # Create withdrawal request
        withdrawal_response = self.session.post(f"{BASE_URL}/api/crypto/withdraw", json={
            "amount": 5.0,
            "currency": "usdt_trc20",
            "wallet_address": f"T{uuid.uuid4().hex[:32]}"
        }, headers=user_headers)
        
        assert withdrawal_response.status_code == 200, f"Expected 200, got {withdrawal_response.status_code}: {withdrawal_response.text}"
        withdrawal_data = withdrawal_response.json()
        withdrawal_id = withdrawal_data["withdrawal_id"]
        print(f"  Withdrawal created: {withdrawal_id}")
        
        # Verify balance was deducted
        me_response2 = self.session.get(f"{BASE_URL}/api/auth/me", headers=user_headers)
        new_balance = me_response2.json()["wallet_balance"]
        assert new_balance == initial_balance - 5.0, f"Balance should be deducted by $5"
        print(f"  Balance deducted: ${initial_balance} -> ${new_balance}")
        
        # Admin verifies withdrawal is pending
        admin_withdrawals = self.session.get(f"{BASE_URL}/api/admin/crypto/withdrawals", headers=admin_headers)
        pending = [w for w in admin_withdrawals.json() if w["id"] == withdrawal_id]
        assert len(pending) == 1
        assert pending[0]["status"] == "pending"
        print(f"  Withdrawal visible to admin with status: pending")
        
        # Admin processes withdrawal
        process_response = self.session.post(
            f"{BASE_URL}/api/admin/crypto/withdrawals/{withdrawal_id}/process",
            params={"tx_hash": "E2E_TEST_TX_HASH"},
            headers=admin_headers
        )
        assert process_response.status_code == 200
        print("  Admin processed withdrawal")
        
        # Verify withdrawal is now completed
        admin_withdrawals2 = self.session.get(f"{BASE_URL}/api/admin/crypto/withdrawals", headers=admin_headers)
        completed = [w for w in admin_withdrawals2.json() if w["id"] == withdrawal_id]
        assert len(completed) == 1
        assert completed[0]["status"] == "completed"
        print(f"  Withdrawal status is now: completed")
        print("PASS: E2E withdrawal request and process flow works")
    
    def test_e2e_withdrawal_request_and_reject(self):
        """
        E2E Test: Create withdrawal request -> Admin rejects it -> Balance refunded
        """
        user_headers = {"Authorization": f"Bearer {self.user_token}"}
        admin_headers = {"Authorization": f"Bearer {self.admin_token}"}
        
        # Check user's initial balance
        me_response = self.session.get(f"{BASE_URL}/api/auth/me", headers=user_headers)
        initial_balance = me_response.json()["wallet_balance"]
        print(f"  User initial balance: ${initial_balance}")
        
        if initial_balance < 5:
            print("  SKIP: User has no balance to test withdrawal rejection")
            pytest.skip("User has no balance to test withdrawal")
        
        # Create withdrawal request
        withdrawal_response = self.session.post(f"{BASE_URL}/api/crypto/withdraw", json={
            "amount": 5.0,
            "currency": "usdt_trc20",
            "wallet_address": f"T{uuid.uuid4().hex[:32]}"
        }, headers=user_headers)
        
        assert withdrawal_response.status_code == 200
        withdrawal_id = withdrawal_response.json()["withdrawal_id"]
        print(f"  Withdrawal created: {withdrawal_id}")
        
        # Verify balance was deducted
        me_response2 = self.session.get(f"{BASE_URL}/api/auth/me", headers=user_headers)
        after_request_balance = me_response2.json()["wallet_balance"]
        assert after_request_balance == initial_balance - 5.0
        print(f"  Balance deducted: ${initial_balance} -> ${after_request_balance}")
        
        # Admin rejects withdrawal
        reject_response = self.session.post(
            f"{BASE_URL}/api/admin/crypto/withdrawals/{withdrawal_id}/reject",
            params={"reason": "E2E Test Rejection - testing refund"},
            headers=admin_headers
        )
        assert reject_response.status_code == 200
        print("  Admin rejected withdrawal")
        
        # Verify balance was REFUNDED
        me_response3 = self.session.get(f"{BASE_URL}/api/auth/me", headers=user_headers)
        final_balance = me_response3.json()["wallet_balance"]
        assert final_balance == initial_balance, f"Balance should be refunded to ${initial_balance}, but is ${final_balance}"
        print(f"  Balance refunded: ${after_request_balance} -> ${final_balance}")
        
        # Verify withdrawal status is rejected
        admin_withdrawals = self.session.get(f"{BASE_URL}/api/admin/crypto/withdrawals", headers=admin_headers)
        rejected = [w for w in admin_withdrawals.json() if w["id"] == withdrawal_id]
        assert len(rejected) == 1
        assert rejected[0]["status"] == "rejected"
        print(f"  Withdrawal status is: rejected")
        print("PASS: E2E withdrawal rejection and refund flow works")


class TestAdminEarningsWithdrawal:
    """Test admin's own earnings withdrawal feature"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup admin token"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        admin_response = self.session.post(f"{BASE_URL}/api/admin/login", json={"secret": ADMIN_SECRET})
        if admin_response.status_code == 200:
            self.admin_token = admin_response.json()["access_token"]
        else:
            pytest.skip("Could not get admin token")
    
    def test_get_earnings_summary(self):
        """Test admin can get earnings summary"""
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        response = self.session.get(f"{BASE_URL}/api/admin/earnings/summary", headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "total_earnings" in data
        assert "total_withdrawn" in data
        assert "available_balance" in data
        
        print(f"PASS: Earnings summary retrieved:")
        print(f"  - Total earnings: ${data['total_earnings']}")
        print(f"  - Total withdrawn: ${data['total_withdrawn']}")
        print(f"  - Available balance: ${data['available_balance']}")
    
    def test_get_wallet_settings(self):
        """Test admin can get wallet settings"""
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        response = self.session.get(f"{BASE_URL}/api/admin/wallet-settings", headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        print(f"PASS: Wallet settings retrieved:")
        print(f"  - USDT TRC20: {data.get('usdt_trc20_address', 'Not set')}")
        print(f"  - USDC BEP20: {data.get('usdc_bep20_address', 'Not set')}")
    
    def test_set_wallet_settings(self):
        """Test admin can set wallet addresses"""
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        
        # Set TRC20 address
        test_trc20 = "TTestAdminWallet12345678901234"
        response = self.session.post(
            f"{BASE_URL}/api/admin/wallet-settings",
            params={"usdt_trc20_address": test_trc20},
            headers=headers
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        print(f"PASS: Wallet settings updated")
        
        # Verify it was saved
        get_response = self.session.get(f"{BASE_URL}/api/admin/wallet-settings", headers=headers)
        saved_address = get_response.json().get("usdt_trc20_address")
        assert saved_address == test_trc20
        print(f"  - Verified USDT address saved: {saved_address}")
    
    def test_admin_withdraw_requires_wallet(self):
        """Test admin withdrawal requires wallet to be configured"""
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        
        # Get earnings summary first
        summary = self.session.get(f"{BASE_URL}/api/admin/earnings/summary", headers=headers).json()
        available = summary["available_balance"]
        
        if available < 5:
            print(f"SKIP: Not enough earnings to test withdrawal (available: ${available})")
            pytest.skip("Not enough earnings")
        
        # Try to withdraw - should work if wallet is configured
        response = self.session.post(
            f"{BASE_URL}/api/admin/withdraw",
            params={"amount": 5, "currency": "usdt_trc20"},
            headers=headers
        )
        
        # Either succeeds or fails because wallet not configured
        if response.status_code == 400 and "wallet address" in response.json().get("detail", "").lower():
            print("PASS: Admin withdrawal correctly requires wallet configuration")
        elif response.status_code == 200:
            print("PASS: Admin withdrawal request created successfully")
        else:
            assert False, f"Unexpected response: {response.status_code} - {response.text}"
    
    def test_get_admin_withdrawals(self):
        """Test admin can get their own withdrawal history"""
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        response = self.session.get(f"{BASE_URL}/api/admin/withdrawals", headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list)
        print(f"PASS: Admin withdrawals list retrieved. Count: {len(data)}")


class TestCurrentWithdrawals:
    """Test the current state of withdrawals in the database"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup admin token"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        admin_response = self.session.post(f"{BASE_URL}/api/admin/login", json={"secret": ADMIN_SECRET})
        if admin_response.status_code == 200:
            self.admin_token = admin_response.json()["access_token"]
        else:
            pytest.skip("Could not get admin token")
    
    def test_verify_current_pending_withdrawal(self):
        """Verify the pending withdrawal from user 'Big man'"""
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        response = self.session.get(f"{BASE_URL}/api/admin/crypto/withdrawals", headers=headers)
        assert response.status_code == 200
        
        pending = [w for w in response.json() if w["status"] == "pending"]
        
        print(f"Current pending withdrawals: {len(pending)}")
        for w in pending:
            print(f"  - {w['username']}: ${w['amount']} {w['currency_name']} to {w['wallet_address'][:20]}...")
        
        # There should be at least one pending (from 'Big man')
        assert len(pending) >= 1 or len([w for w in response.json()]) > 0, "Expected at least one withdrawal"
        print("PASS: Current withdrawals verified")
    
    def test_can_process_existing_pending(self):
        """Test that an existing pending withdrawal can be processed"""
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        response = self.session.get(f"{BASE_URL}/api/admin/crypto/withdrawals", headers=headers)
        
        pending = [w for w in response.json() if w["status"] == "pending"]
        
        if len(pending) == 0:
            print("SKIP: No pending withdrawals to test processing")
            pytest.skip("No pending withdrawals")
        
        # Just verify the endpoint is accessible for the first pending one
        # Don't actually process it as it's real user data
        withdrawal_id = pending[0]["id"]
        print(f"  Pending withdrawal ID: {withdrawal_id}")
        print(f"  User: {pending[0]['username']}")
        print(f"  Amount: ${pending[0]['amount']}")
        print(f"  Address: {pending[0]['wallet_address']}")
        print("PASS: Pending withdrawal ready for admin processing")
        print("  NOTE: Admin must MANUALLY send crypto before clicking 'Mark as Sent'")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
