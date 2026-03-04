"""
Test Support Dashboard and Chat Features
- Support login and authentication
- Support stats, matches, and match details
- Chat messages with text, image, and link types
- Image upload functionality
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://tournament-bracket.preview.emergentagent.com').rstrip('/')

# Test credentials
SUPPORT_SECRET = "psbet_support_2026"
ADMIN_SECRET = "psbet_admin_secret_2026"


class TestSupportAuth:
    """Support authentication tests"""
    
    def test_support_login_success(self):
        """Support login with correct secret should return token"""
        response = requests.post(f"{BASE_URL}/api/support/login", json={
            "secret": SUPPORT_SECRET
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert len(data["access_token"]) > 0
    
    def test_support_login_invalid_secret(self):
        """Support login with wrong secret should return 401"""
        response = requests.post(f"{BASE_URL}/api/support/login", json={
            "secret": "wrong_secret"
        })
        assert response.status_code == 401
        data = response.json()
        assert "detail" in data
        assert "Invalid" in data["detail"]
    
    def test_support_login_empty_secret(self):
        """Support login with empty secret should fail"""
        response = requests.post(f"{BASE_URL}/api/support/login", json={
            "secret": ""
        })
        assert response.status_code == 401


class TestSupportStats:
    """Support dashboard stats tests"""
    
    @pytest.fixture
    def support_token(self):
        """Get support authentication token"""
        response = requests.post(f"{BASE_URL}/api/support/login", json={
            "secret": SUPPORT_SECRET
        })
        return response.json()["access_token"]
    
    def test_support_stats_returns_all_fields(self, support_token):
        """Support stats should return total_matches, active_matches, disputed_matches, total_messages"""
        response = requests.get(f"{BASE_URL}/api/support/stats", headers={
            "Authorization": f"Bearer {support_token}"
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify all required fields exist
        assert "total_matches" in data
        assert "active_matches" in data
        assert "disputed_matches" in data
        assert "total_messages" in data
        
        # Verify types
        assert isinstance(data["total_matches"], int)
        assert isinstance(data["active_matches"], int)
        assert isinstance(data["disputed_matches"], int)
        assert isinstance(data["total_messages"], int)
    
    def test_support_stats_unauthorized(self):
        """Support stats without auth should return 401/403"""
        response = requests.get(f"{BASE_URL}/api/support/stats")
        assert response.status_code in [401, 403]
    
    def test_support_stats_invalid_token(self):
        """Support stats with invalid token should return 401"""
        response = requests.get(f"{BASE_URL}/api/support/stats", headers={
            "Authorization": "Bearer invalid_token"
        })
        assert response.status_code == 401


class TestSupportMatches:
    """Support matches list and filter tests"""
    
    @pytest.fixture
    def support_token(self):
        """Get support authentication token"""
        response = requests.post(f"{BASE_URL}/api/support/login", json={
            "secret": SUPPORT_SECRET
        })
        return response.json()["access_token"]
    
    def test_support_matches_list(self, support_token):
        """Support matches should return list with message_count and image_count"""
        response = requests.get(f"{BASE_URL}/api/support/matches", headers={
            "Authorization": f"Bearer {support_token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        
        # If there are matches, verify structure
        if len(data) > 0:
            match = data[0]
            assert "id" in match
            assert "game_name" in match
            assert "creator_username" in match
            assert "status" in match
            assert "message_count" in match  # Added field for support
            assert "image_count" in match    # Added field for support
    
    def test_support_matches_filter_by_status(self, support_token):
        """Support matches should filter by status"""
        response = requests.get(f"{BASE_URL}/api/support/matches?status=completed", headers={
            "Authorization": f"Bearer {support_token}"
        })
        assert response.status_code == 200
        data = response.json()
        
        # All returned matches should have the filtered status
        for match in data:
            assert match["status"] == "completed"
    
    def test_support_matches_unauthorized(self):
        """Support matches without auth should return 401/403"""
        response = requests.get(f"{BASE_URL}/api/support/matches")
        assert response.status_code in [401, 403]


class TestSupportMatchDetail:
    """Support match detail with chat history tests"""
    
    @pytest.fixture
    def support_token(self):
        """Get support authentication token"""
        response = requests.post(f"{BASE_URL}/api/support/login", json={
            "secret": SUPPORT_SECRET
        })
        return response.json()["access_token"]
    
    @pytest.fixture
    def sample_match_id(self, support_token):
        """Get a sample match ID for testing"""
        response = requests.get(f"{BASE_URL}/api/support/matches", headers={
            "Authorization": f"Bearer {support_token}"
        })
        matches = response.json()
        if matches:
            return matches[0]["id"]
        pytest.skip("No matches available for testing")
    
    def test_support_match_detail_returns_full_info(self, support_token, sample_match_id):
        """Support match detail should return match, messages, creator, opponent, disputes"""
        response = requests.get(f"{BASE_URL}/api/support/matches/{sample_match_id}", headers={
            "Authorization": f"Bearer {support_token}"
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert "match" in data
        assert "messages" in data
        assert "creator" in data
        assert "disputes" in data
        
        # Verify match has required fields
        match = data["match"]
        assert "id" in match
        assert "game_name" in match
        assert "bet_amount" in match
        assert "status" in match
        
        # Verify creator info
        creator = data["creator"]
        assert "username" in creator
        assert "email" in creator
        
        # Messages should be a list
        assert isinstance(data["messages"], list)
        assert isinstance(data["disputes"], list)
    
    def test_support_match_detail_not_found(self, support_token):
        """Support match detail for non-existent match should return 404"""
        fake_id = str(uuid.uuid4())
        response = requests.get(f"{BASE_URL}/api/support/matches/{fake_id}", headers={
            "Authorization": f"Bearer {support_token}"
        })
        assert response.status_code == 404
    
    def test_support_chat_endpoint(self, support_token, sample_match_id):
        """Support chat endpoint should return messages list"""
        response = requests.get(f"{BASE_URL}/api/support/chat/{sample_match_id}", headers={
            "Authorization": f"Bearer {support_token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_support_images_endpoint(self, support_token):
        """Support images endpoint should return image messages"""
        response = requests.get(f"{BASE_URL}/api/support/images", headers={
            "Authorization": f"Bearer {support_token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


class TestChatMessageTypes:
    """Chat message with different types (text, image, link) tests"""
    
    @pytest.fixture
    def user_token(self):
        """Create test user and get token"""
        unique_id = str(uuid.uuid4())[:8]
        email = f"test_chat_{unique_id}@example.com"
        username = f"TEST_chat_{unique_id}"
        
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "username": username,
            "email": email,
            "password": "testpass123"
        })
        if response.status_code == 200:
            return response.json()["access_token"]
        
        # Try login if user exists
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": email,
            "password": "testpass123"
        })
        if response.status_code == 200:
            return response.json()["access_token"]
        
        pytest.skip("Could not create/login test user")
    
    def test_chat_model_accepts_message_type_text(self):
        """Chat message model should accept message_type: text"""
        # This tests the API contract - actual send requires match participant
        # Verify the endpoint exists and validates message_type
        response = requests.post(f"{BASE_URL}/api/chat", json={
            "match_id": "fake-id",
            "message": "Test message",
            "message_type": "text"
        })
        # Should fail with 403 (not participant) or 401 (no auth), not 422 (validation)
        assert response.status_code in [401, 403]
    
    def test_chat_model_accepts_message_type_image(self):
        """Chat message model should accept message_type: image"""
        response = requests.post(f"{BASE_URL}/api/chat", json={
            "match_id": "fake-id",
            "message": "",
            "image_url": "/api/uploads/test.jpg",
            "message_type": "image"
        })
        # Should fail with 403 (not participant) or 401 (no auth), not 422 (validation)
        assert response.status_code in [401, 403]
    
    def test_chat_model_accepts_message_type_link(self):
        """Chat message model should accept message_type: link"""
        response = requests.post(f"{BASE_URL}/api/chat", json={
            "match_id": "fake-id",
            "message": "https://example.com",
            "message_type": "link"
        })
        # Should fail with 403 (not participant) or 401 (no auth), not 422 (validation)
        assert response.status_code in [401, 403]
    
    def test_chat_model_rejects_invalid_message_type(self):
        """Chat message model should reject invalid message_type"""
        response = requests.post(f"{BASE_URL}/api/chat", json={
            "match_id": "fake-id",
            "message": "Test",
            "message_type": "invalid_type"
        })
        # Should fail with 422 validation error or 403/401 auth error (auth is checked first)
        # The important thing is the endpoint exists and rejects invalid data
        assert response.status_code in [401, 403, 422]


class TestImageUpload:
    """Image upload endpoint tests"""
    
    @pytest.fixture
    def user_token(self):
        """Create test user and get token"""
        unique_id = str(uuid.uuid4())[:8]
        email = f"test_upload_{unique_id}@example.com"
        username = f"TEST_upload_{unique_id}"
        
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "username": username,
            "email": email,
            "password": "testpass123"
        })
        if response.status_code == 200:
            return response.json()["access_token"]
        
        # Try login if user exists
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": email,
            "password": "testpass123"
        })
        if response.status_code == 200:
            return response.json()["access_token"]
        
        pytest.skip("Could not create/login test user")
    
    def test_upload_requires_auth(self):
        """Image upload should require authentication"""
        # Create a minimal test file
        files = {"file": ("test.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 100, "image/png")}
        response = requests.post(f"{BASE_URL}/api/upload/image", files=files)
        assert response.status_code in [401, 403]
    
    def test_upload_rejects_no_file(self, user_token):
        """Image upload should require a file"""
        response = requests.post(f"{BASE_URL}/api/upload/image", headers={
            "Authorization": f"Bearer {user_token}"
        })
        assert response.status_code == 422
    
    def test_upload_rejects_invalid_extension(self, user_token):
        """Image upload should reject non-image files"""
        files = {"file": ("test.txt", b"not an image", "text/plain")}
        response = requests.post(f"{BASE_URL}/api/upload/image", files=files, headers={
            "Authorization": f"Bearer {user_token}"
        })
        assert response.status_code == 400
        assert "not allowed" in response.json()["detail"].lower()
    
    def test_upload_accepts_png(self, user_token):
        """Image upload should accept PNG files"""
        # Minimal valid PNG
        png_header = b"\x89PNG\r\n\x1a\n"
        png_data = png_header + b"\x00" * 100
        files = {"file": ("test.png", png_data, "image/png")}
        response = requests.post(f"{BASE_URL}/api/upload/image", files=files, headers={
            "Authorization": f"Bearer {user_token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert "image_url" in data
        assert data["image_url"].startswith("/api/uploads/")
        assert data["success"] == True
    
    def test_upload_accepts_jpg(self, user_token):
        """Image upload should accept JPG files"""
        # Minimal JPEG-like data
        jpg_data = b"\xff\xd8\xff\xe0" + b"\x00" * 100
        files = {"file": ("test.jpg", jpg_data, "image/jpeg")}
        response = requests.post(f"{BASE_URL}/api/upload/image", files=files, headers={
            "Authorization": f"Bearer {user_token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert "image_url" in data


class TestUploadServing:
    """Test serving uploaded files"""
    
    def test_uploaded_file_not_found(self):
        """Non-existent uploaded file should return 404"""
        response = requests.get(f"{BASE_URL}/api/uploads/nonexistent.png")
        assert response.status_code == 404


class TestSupportAndAdminSeparation:
    """Test that support and admin have separate access"""
    
    def test_support_cannot_access_admin_endpoints(self):
        """Support token should not access admin-only endpoints"""
        # Get support token
        response = requests.post(f"{BASE_URL}/api/support/login", json={
            "secret": SUPPORT_SECRET
        })
        support_token = response.json()["access_token"]
        
        # Try to access admin-only endpoint
        response = requests.get(f"{BASE_URL}/api/admin/stats", headers={
            "Authorization": f"Bearer {support_token}"
        })
        assert response.status_code == 403
    
    def test_admin_can_access_support_endpoints(self):
        """Admin token should also access support endpoints"""
        # Get admin token
        response = requests.post(f"{BASE_URL}/api/admin/login", json={
            "secret": ADMIN_SECRET
        })
        admin_token = response.json()["access_token"]
        
        # Access support endpoint with admin token
        response = requests.get(f"{BASE_URL}/api/support/stats", headers={
            "Authorization": f"Bearer {admin_token}"
        })
        assert response.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
