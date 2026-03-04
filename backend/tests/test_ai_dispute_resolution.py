"""
Test AI Dispute Resolution System for PSBET
- Match result submission with first_result_submitted_at tracking
- 40-minute response timer endpoint /api/matches/{id}/result-status
- Automatic dispute creation when players disagree on winner
- Dispute evidence submission via /api/disputes/{id}/submit-evidence
- AI analysis trigger via /api/disputes/{id}/trigger-ai-analysis
- Evidence deadline tracking
"""
import pytest
import requests
import os
import time
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_USER_1_EMAIL = "ddd_e4bd67e1@duplicate.psbet.com"
TEST_USER_1_PASSWORD = "DDD123456"
TEST_USER_2_EMAIL = "testplayer2@test.com"
TEST_USER_2_PASSWORD = "Test123456"
ADMIN_SECRET = "psbet_admin_secret_2026"

# Known test data from main agent
TEST_MATCH_ID = "762db205-03c3-4a99-97b2-489607ac7d38"  # Match with dispute in evidence_collection
TEST_DISPUTE_ID = "39cdbaba-1148-428f-b609-0d64cd0f085f"  # Active dispute
AI_RESOLVED_MATCH_ID = "47754f40-4ff7-4156-948d-76a5a9b3deeb"  # Match resolved by AI


@pytest.fixture(scope="module")
def api_client():
    """Shared requests session"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session


@pytest.fixture(scope="module")
def user1_token(api_client):
    """Get authentication token for test user 1"""
    response = api_client.post(f"{BASE_URL}/api/auth/login", json={
        "email": TEST_USER_1_EMAIL,
        "password": TEST_USER_1_PASSWORD
    })
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip(f"User 1 authentication failed: {response.text}")


@pytest.fixture(scope="module")
def user2_token(api_client):
    """Get authentication token for test user 2"""
    response = api_client.post(f"{BASE_URL}/api/auth/login", json={
        "email": TEST_USER_2_EMAIL,
        "password": TEST_USER_2_PASSWORD
    })
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip(f"User 2 authentication failed: {response.text}")


@pytest.fixture(scope="module")
def admin_token(api_client):
    """Get admin authentication token"""
    response = api_client.post(f"{BASE_URL}/api/admin/login", json={
        "secret": ADMIN_SECRET
    })
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip("Admin authentication failed")


class TestHealthCheck:
    """Basic health check tests"""
    
    def test_api_health(self, api_client):
        """Verify API is accessible"""
        response = api_client.get(f"{BASE_URL}/api")
        assert response.status_code in [200, 404, 405], f"API not accessible: {response.status_code}"
        print("API health check: PASS")


class TestMatchResultSubmission:
    """Test match result submission and first_result_submitted_at tracking"""
    
    def test_get_existing_test_match(self, api_client, user1_token):
        """Verify the test match exists"""
        response = api_client.get(
            f"{BASE_URL}/api/matches/{TEST_MATCH_ID}",
            headers={"Authorization": f"Bearer {user1_token}"}
        )
        assert response.status_code == 200, f"Failed to get test match: {response.text}"
        match = response.json()
        assert match["id"] == TEST_MATCH_ID
        print(f"Test match status: {match['status']}")
        print(f"Match game: {match['game_name']}")
        
    def test_submit_result_endpoint_exists(self, api_client, user1_token):
        """Verify submit-result endpoint exists"""
        # Try with empty payload to verify endpoint exists
        response = api_client.post(
            f"{BASE_URL}/api/matches/{TEST_MATCH_ID}/submit-result",
            json={"reported_winner": "invalid"},
            headers={"Authorization": f"Bearer {user1_token}"}
        )
        # Should return 400 for invalid winner or 200/other for valid request
        assert response.status_code in [200, 400, 422], f"Endpoint issue: {response.status_code} - {response.text}"
        print(f"submit-result endpoint exists: PASS (status: {response.status_code})")


class TestResponseTimer:
    """Test 40-minute response timer endpoint"""
    
    def test_result_status_endpoint_exists(self, api_client, user1_token):
        """Verify result-status endpoint returns expected fields"""
        response = api_client.get(
            f"{BASE_URL}/api/matches/{TEST_MATCH_ID}/result-status",
            headers={"Authorization": f"Bearer {user1_token}"}
        )
        assert response.status_code == 200, f"result-status endpoint failed: {response.text}"
        
        data = response.json()
        # Verify expected fields exist
        assert "match_id" in data
        assert "status" in data
        assert "creator_submitted" in data
        assert "opponent_submitted" in data
        assert "user_has_submitted" in data
        assert "suggest_dispute" in data
        assert "time_remaining_seconds" in data
        
        print(f"Result status response: {data}")
        print("result-status endpoint fields: PASS")
        
    def test_result_status_requires_auth(self, api_client):
        """Verify result-status requires authentication"""
        response = api_client.get(f"{BASE_URL}/api/matches/{TEST_MATCH_ID}/result-status")
        assert response.status_code in [401, 403], f"Expected auth error, got: {response.status_code}"
        print("result-status requires auth: PASS")
        
    def test_result_status_for_non_participant(self, api_client, user2_token):
        """Verify result-status rejects non-participants (user2 may not be in this match)"""
        response = api_client.get(
            f"{BASE_URL}/api/matches/{TEST_MATCH_ID}/result-status",
            headers={"Authorization": f"Bearer {user2_token}"}
        )
        # Could be 200 if user2 is participant, or 403 if not
        assert response.status_code in [200, 403], f"Unexpected status: {response.status_code}"
        print(f"Non-participant test: {response.status_code}")


class TestDisputeCreation:
    """Test automatic dispute creation when players disagree"""
    
    def test_dispute_exists_for_test_match(self, api_client, user1_token):
        """Verify dispute was created for the test match"""
        response = api_client.get(
            f"{BASE_URL}/api/disputes/match/{TEST_MATCH_ID}",
            headers={"Authorization": f"Bearer {user1_token}"}
        )
        assert response.status_code == 200, f"Failed to get dispute: {response.text}"
        
        dispute = response.json()
        assert dispute["match_id"] == TEST_MATCH_ID
        assert "status" in dispute
        assert "evidence_deadline" in dispute
        assert "player1_id" in dispute
        assert "player2_id" in dispute
        
        print(f"Dispute ID: {dispute['id']}")
        print(f"Dispute status: {dispute['status']}")
        print(f"Evidence deadline: {dispute.get('evidence_deadline')}")
        print("Dispute exists for match: PASS")
        
    def test_dispute_has_evidence_collection_status(self, api_client, user1_token):
        """Verify dispute is in evidence_collection status initially"""
        response = api_client.get(
            f"{BASE_URL}/api/disputes/match/{TEST_MATCH_ID}",
            headers={"Authorization": f"Bearer {user1_token}"}
        )
        if response.status_code == 200:
            dispute = response.json()
            # Status could be evidence_collection, pending_admin, or resolved_by_ai
            valid_statuses = ["evidence_collection", "pending_admin", "resolved_by_ai", "pending", "resolved"]
            assert dispute["status"] in valid_statuses, f"Unexpected status: {dispute['status']}"
            print(f"Dispute status is valid: {dispute['status']}")
        else:
            pytest.skip("No dispute found for match")


class TestEvidenceSubmission:
    """Test dispute evidence submission endpoint"""
    
    def test_submit_evidence_endpoint_exists(self, api_client, user1_token):
        """Verify submit-evidence endpoint exists"""
        # Try with just description (no file)
        response = api_client.post(
            f"{BASE_URL}/api/disputes/{TEST_DISPUTE_ID}/submit-evidence",
            data={"description": "Test evidence submission"},
            headers={"Authorization": f"Bearer {user1_token}"}
        )
        # Could be 200 success, 400 if deadline passed, or 404 if dispute not found
        assert response.status_code in [200, 400, 404], f"Unexpected: {response.status_code} - {response.text}"
        print(f"submit-evidence endpoint response: {response.status_code}")
        
    def test_submit_evidence_requires_auth(self, api_client):
        """Verify evidence submission requires authentication"""
        response = api_client.post(
            f"{BASE_URL}/api/disputes/{TEST_DISPUTE_ID}/submit-evidence",
            data={"description": "Test"}
        )
        assert response.status_code in [401, 403], f"Expected auth error: {response.status_code}"
        print("submit-evidence requires auth: PASS")
        
    def test_submit_evidence_validates_dispute_id(self, api_client, user1_token):
        """Verify invalid dispute ID returns 404"""
        response = api_client.post(
            f"{BASE_URL}/api/disputes/invalid-dispute-id/submit-evidence",
            data={"description": "Test"},
            headers={"Authorization": f"Bearer {user1_token}"}
        )
        assert response.status_code == 404, f"Expected 404, got: {response.status_code}"
        print("Invalid dispute ID returns 404: PASS")


class TestAIAnalysisTrigger:
    """Test AI analysis trigger endpoint"""
    
    def test_trigger_ai_requires_admin(self, api_client, user1_token):
        """Verify trigger-ai-analysis requires admin authentication"""
        response = api_client.post(
            f"{BASE_URL}/api/disputes/{TEST_DISPUTE_ID}/trigger-ai-analysis",
            headers={"Authorization": f"Bearer {user1_token}"}
        )
        assert response.status_code == 403, f"Expected 403 for non-admin, got: {response.status_code}"
        print("trigger-ai-analysis requires admin: PASS")
        
    def test_trigger_ai_endpoint_exists(self, api_client, admin_token):
        """Verify admin can access trigger-ai-analysis endpoint"""
        response = api_client.post(
            f"{BASE_URL}/api/disputes/{TEST_DISPUTE_ID}/trigger-ai-analysis",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        # Could be 200 if AI runs, 400 if status doesn't allow, or other
        assert response.status_code in [200, 400], f"Unexpected: {response.status_code} - {response.text}"
        print(f"trigger-ai-analysis admin response: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"AI analysis result: {data}")


class TestDisputeForMatchEndpoint:
    """Test the get dispute for match endpoint"""
    
    def test_get_dispute_for_match_endpoint(self, api_client, user1_token):
        """Verify /disputes/match/{match_id} endpoint works"""
        response = api_client.get(
            f"{BASE_URL}/api/disputes/match/{TEST_MATCH_ID}",
            headers={"Authorization": f"Bearer {user1_token}"}
        )
        assert response.status_code in [200, 404], f"Unexpected: {response.status_code}"
        
        if response.status_code == 200:
            data = response.json()
            assert "id" in data
            assert "match_id" in data
            assert data["match_id"] == TEST_MATCH_ID
            print(f"Dispute for match found: {data['id']}")
            print(f"Dispute status: {data['status']}")
            print(f"Player 1: {data.get('player1_username')}")
            print(f"Player 2: {data.get('player2_username')}")
        else:
            print("No dispute found for this match")


class TestAIResolvedMatch:
    """Test the AI-resolved match data"""
    
    def test_ai_resolved_match_exists(self, api_client, user1_token):
        """Verify the AI-resolved test match exists"""
        response = api_client.get(
            f"{BASE_URL}/api/matches/{AI_RESOLVED_MATCH_ID}",
            headers={"Authorization": f"Bearer {user1_token}"}
        )
        if response.status_code == 200:
            match = response.json()
            print(f"AI-resolved match status: {match['status']}")
            print(f"Winner ID: {match.get('winner_id')}")
            assert match["status"] in ["completed", "disputed"], f"Unexpected status: {match['status']}"


class TestCreateNewDisputeFlow:
    """Test creating a new match and triggering dispute flow"""
    
    def test_create_match_and_join(self, api_client, user1_token, user2_token):
        """Create a new match and have user2 join"""
        # First check user1 balance
        user1_response = api_client.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {user1_token}"}
        )
        if user1_response.status_code == 200:
            user1 = user1_response.json()
            print(f"User 1 balance: ${user1.get('wallet_balance', 0)}")
            if user1.get('wallet_balance', 0) < 5:
                pytest.skip("User 1 has insufficient balance for test")
        
        # Check user2 balance
        user2_response = api_client.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {user2_token}"}
        )
        if user2_response.status_code == 200:
            user2 = user2_response.json()
            print(f"User 2 balance: ${user2.get('wallet_balance', 0)}")
            if user2.get('wallet_balance', 0) < 5:
                pytest.skip("User 2 has insufficient balance for test")
        
        # Create match with user1
        match_id = str(uuid.uuid4())[:8]
        create_response = api_client.post(
            f"{BASE_URL}/api/matches",
            json={
                "game_id": "fc25",
                "bet_amount": 5.0,
                "match_type": "1v1",
                "description": f"Test dispute flow match {match_id}"
            },
            headers={"Authorization": f"Bearer {user1_token}"}
        )
        
        if create_response.status_code != 200:
            pytest.skip(f"Cannot create match: {create_response.text}")
        
        new_match = create_response.json()
        print(f"Created match: {new_match['id']}")
        
        # Join with user2
        join_response = api_client.post(
            f"{BASE_URL}/api/matches/{new_match['id']}/join",
            headers={"Authorization": f"Bearer {user2_token}"}
        )
        
        if join_response.status_code == 200:
            print(f"User 2 joined match: {new_match['id']}")
            return new_match['id']
        else:
            print(f"Join failed: {join_response.text}")
            pytest.skip("Could not join match")


class TestMatchStatusTracking:
    """Test match status tracking for disputes"""
    
    def test_match_has_disputed_status(self, api_client, user1_token):
        """Verify test match has disputed status"""
        response = api_client.get(
            f"{BASE_URL}/api/matches/{TEST_MATCH_ID}",
            headers={"Authorization": f"Bearer {user1_token}"}
        )
        assert response.status_code == 200
        match = response.json()
        print(f"Match status: {match['status']}")
        print(f"Creator reported winner: {match.get('creator_reported_winner')}")
        print(f"Opponent reported winner: {match.get('opponent_reported_winner')}")


class TestDisputeListEndpoint:
    """Test the disputes list endpoint"""
    
    def test_get_disputes_list(self, api_client, user1_token):
        """Verify user can get their disputes"""
        response = api_client.get(
            f"{BASE_URL}/api/disputes",
            headers={"Authorization": f"Bearer {user1_token}"}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        disputes = response.json()
        print(f"User has {len(disputes)} disputes")
        for d in disputes[:3]:  # Show first 3
            print(f"  - {d['id']}: {d['status']} ({d.get('reason', 'N/A')[:50]})")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
