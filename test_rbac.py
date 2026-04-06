"""
Quick test script to verify RBAC implementation
Run this after seeding test users to the database
"""

import requests
import json

BASE_URL = "http://localhost:8000/api"

def print_section(title):
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print('=' * 60)

def test_signup():
    """Test creating users with different roles"""
    print_section("TEST 1: User Signup with Different Roles")
    
    users = [
        {"username": "customer1", "password": "pass123", "role": "customer"},
        {"username": "supplier1", "password": "pass123", "role": "supplier"},
        {"username": "admin1", "password": "pass123", "role": "admin"},
    ]
    
    for user in users:
        response = requests.post(f"{BASE_URL}/signup", json=user)
        if response.status_code == 200:
            print(f"✓ Created {user['role']} user: {user['username']}")
            print(f"  Response: {response.json()}")
        else:
            print(f"✗ Failed to create {user['role']} user: {response.text}")

def test_login(username, password):
    """Test login and return token"""
    print_section(f"TEST 2: Login as {username}")
    
    response = requests.post(f"{BASE_URL}/login", json={"username": username, "password": password})
    if response.status_code == 200:
        data = response.json()
        print(f"✓ Login successful")
        print(f"  Role: {data['role']}")
        print(f"  Token (first 50 chars): {data['access_token'][:50]}...")
        return data['access_token']
    else:
        print(f"✗ Login failed: {response.text}")
        return None

def test_admin_endpoint(token, role):
    """Test accessing admin endpoint with different roles"""
    print_section(f"TEST 3: Access Admin Endpoint as {role}")
    
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{BASE_URL}/admin/stats", headers=headers)
    
    if response.status_code == 200:
        print(f"✓ Admin endpoint accessible")
        print(f"  Stats: {response.json()}")
    elif response.status_code == 403:
        print(f"✓ Correctly denied access ({response.json()['detail']})")
    else:
        print(f"✗ Unexpected error: {response.status_code} - {response.text}")

def test_role_validation():
    """Test that invalid roles are rejected"""
    print_section("TEST 4: Invalid Role Validation")
    
    response = requests.post(f"{BASE_URL}/signup", json={
        "username": "invalidrole",
        "password": "pass123",
        "role": "invalid_role"
    })
    
    if response.status_code != 200:
        print(f"✓ Invalid role correctly rejected")
        print(f"  Response: {response.json()}")
    else:
        print(f"✗ Invalid role was accepted (should have been rejected)")

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  FASTAPI RBAC IMPLEMENTATION TEST")
    print("=" * 60)
    
    # Test 1: Signup
    test_signup()
    
    # Test 2-4: Login and RBAC
    customer_token = test_login("customer1", "pass123")
    if customer_token:
        test_admin_endpoint(customer_token, "customer")
    
    admin_token = test_login("admin1", "pass123")
    if admin_token:
        test_admin_endpoint(admin_token, "admin")
    
    # Test 5: Role validation
    test_role_validation()
    
    print("\n" + "=" * 60)
    print("  TESTS COMPLETE")
    print("=" * 60 + "\n")
