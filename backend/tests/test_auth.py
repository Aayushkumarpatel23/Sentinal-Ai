"""Tests for mobile OTP login, registration, JWT auth, and password recovery."""


def test_register_and_otp_login(client):
    # 1. Send registration OTP
    otp_res = client.post(
        "/api/auth/send-otp",
        json={"country_code": "+91", "mobile_number": "9811122233", "purpose": "register"},
    )
    assert otp_res.status_code == 200
    data = otp_res.json()
    assert data["mock_otp_mode"] is True
    otp_code = data["dev_mock_otp"]

    # 2. Register user with OTP
    reg_res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Operator",
            "country_code": "+91",
            "mobile_number": "9811122233",
            "password": "TestPass@123",
            "otp": otp_code,
        },
    )
    assert reg_res.status_code == 201
    assert reg_res.json()["user"]["is_verified"] is True

    # 3. Login via OTP
    login_otp_res = client.post(
        "/api/auth/send-otp",
        json={"country_code": "+91", "mobile_number": "9811122233", "purpose": "login"},
    )
    assert login_otp_res.status_code == 200
    login_otp = login_otp_res.json()["dev_mock_otp"]

    verify_res = client.post(
        "/api/auth/verify-otp",
        json={"country_code": "+91", "mobile_number": "9811122233", "otp": login_otp, "purpose": "login"},
    )
    assert verify_res.status_code == 200
    token = verify_res.json()["access_token"]

    # 4. Access protected profile endpoint
    me_res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    assert me_res.json()["mobile_number"] == "+919811122233"


def test_password_recovery_flow(client):
    rec_res = client.post(
        "/api/auth/send-otp",
        json={"country_code": "+91", "mobile_number": "9999999999", "purpose": "recovery"},
    )
    assert rec_res.status_code == 200
    rec_otp = rec_res.json()["dev_mock_otp"]

    reset_res = client.post(
        "/api/auth/reset-password",
        json={
            "country_code": "+91",
            "mobile_number": "9999999999",
            "otp": rec_otp,
            "new_password": "Sentinel@2026",
        },
    )
    assert reset_res.status_code == 200
    assert reset_res.json()["success"] is True


def test_unauthenticated_blocked(client):
    res = client.get("/api/cameras")
    assert res.status_code == 401
