"""Integration tests for the payment API endpoints."""


class TestProcessPayment:
    """POST /payments integration tests."""

    def test_authorized_payment(self, client, valid_payment_request):
        response = client.post("/payments", json=valid_payment_request)

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "Authorized"
        assert data["last_four_card_digits"] == "8877"
        assert data["expiry_month"] == 4
        assert data["expiry_year"] == 2030
        assert data["currency"] == "GBP"
        assert data["amount"] == 100
        assert "id" in data

    def test_declined_payment(self, client, valid_payment_request, fake_bank_client):
        fake_bank_client.authorized = False

        response = client.post("/payments", json=valid_payment_request)

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "Declined"

    def test_rejected_invalid_card(self, client):
        response = client.post("/payments", json={
            "card_number": "abc",
            "expiry_month": 4,
            "expiry_year": 2030,
            "currency": "GBP",
            "amount": 100,
            "cvv": "123",
        })

        assert response.status_code == 422
        data = response.json()
        assert data["status"] == "Rejected"
        assert any(e["code"] == "CARD_NUMBER_NOT_NUMERIC" for e in data["errors"])
        assert len(data["errors"]) > 0

    def test_rejected_expired_card(self, client):
        response = client.post("/payments", json={
            "card_number": "2222405343248877",
            "expiry_month": 1,
            "expiry_year": 2020,
            "currency": "GBP",
            "amount": 100,
            "cvv": "123",
        })

        assert response.status_code == 422
        data = response.json()
        assert data["status"] == "Rejected"
        assert any(e["code"] == "EXPIRY_DATE_IN_PAST" for e in data["errors"])

    def test_rejected_bad_currency(self, client):
        response = client.post("/payments", json={
            "card_number": "2222405343248877",
            "expiry_month": 4,
            "expiry_year": 2030,
            "currency": "JPY",
            "amount": 100,
            "cvv": "123",
        })

        assert response.status_code == 422
        data = response.json()
        assert data["status"] == "Rejected"

    def test_rejected_zero_amount(self, client):
        response = client.post("/payments", json={
            "card_number": "2222405343248877",
            "expiry_month": 4,
            "expiry_year": 2030,
            "currency": "GBP",
            "amount": 0,
            "cvv": "123",
        })

        assert response.status_code == 422
        data = response.json()
        assert data["status"] == "Rejected"

    def test_rejected_multiple_errors(self, client):
        """All validation errors returned together."""
        response = client.post("/payments", json={
            "card_number": "short",
            "expiry_month": 13,
            "expiry_year": 2030,
            "currency": "XYZ",
            "amount": -1,
            "cvv": "1",
        })

        assert response.status_code == 422
        data = response.json()
        assert len(data["errors"]) >= 4
        # Verify structured format
        for error in data["errors"]:
            assert "field" in error
            assert "code" in error
            assert "message" in error

    def test_missing_required_fields(self, client):
        """Pydantic layer catches missing fields before domain validation."""
        response = client.post("/payments", json={})
        assert response.status_code == 422

    def test_no_cvv_in_response(self, client, valid_payment_request):
        """CVV must never appear in the response."""
        response = client.post("/payments", json=valid_payment_request)
        data = response.json()
        assert "cvv" not in data

    def test_no_full_card_in_response(self, client, valid_payment_request):
        """Full card number must never appear in the response."""
        response = client.post("/payments", json=valid_payment_request)
        data = response.json()
        assert "card_number" not in data
        assert data["last_four_card_digits"] == "8877"


class TestEdgeCases:

    def test_duplicate_payment_creates_separate_ids(self, client, valid_payment_request):
        """Same card details submitted twice should produce two distinct payments."""
        response1 = client.post("/payments", json=valid_payment_request)
        response2 = client.post("/payments", json=valid_payment_request)

        assert response1.json()["id"] != response2.json()["id"]

    def test_response_contains_all_expected_fields(self, client, valid_payment_request):
        """Verify the complete field set — no missing or unexpected fields."""
        response = client.post("/payments", json=valid_payment_request)
        data = response.json()
        expected_fields = {"id", "status", "last_four_card_digits", "expiry_month", "expiry_year", "currency", "amount"}
        assert set(data.keys()) == expected_fields

    def test_large_amount_accepted(self, client):
        """Gateway should not impose arbitrary upper limits."""
        response = client.post("/payments", json={
            "card_number": "2222405343248877",
            "expiry_month": 4,
            "expiry_year": 2030,
            "currency": "GBP",
            "amount": 999999999,
            "cvv": "123",
        })
        assert response.status_code == 200
        assert response.json()["amount"] == 999999999


class TestRetrievePayment:
    """GET /payments/{id} integration tests."""

    def test_retrieve_existing_payment(self, client, valid_payment_request):
        # Create a payment
        post_response = client.post("/payments", json=valid_payment_request)
        payment_id = post_response.json()["id"]

        # Retrieve it
        get_response = client.get(f"/payments/{payment_id}")

        assert get_response.status_code == 200
        data = get_response.json()
        assert data["id"] == payment_id
        assert data["status"] == "Authorized"
        assert data["last_four_card_digits"] == "8877"
        assert data["currency"] == "GBP"
        assert data["amount"] == 100

    def test_retrieve_nonexistent_payment(self, client):
        response = client.get("/payments/550e8400-e29b-41d4-a716-446655440000")

        assert response.status_code == 404
        assert response.json()["detail"] == "Payment not found"

    def test_retrieve_invalid_uuid(self, client):
        response = client.get("/payments/not-a-uuid")
        assert response.status_code == 422

    def test_round_trip_data_integrity(self, client, valid_payment_request):
        """POST then GET should return consistent, masked data."""
        post_data = client.post("/payments", json=valid_payment_request).json()
        get_data = client.get(f"/payments/{post_data['id']}").json()

        assert post_data == get_data


class TestHealthCheck:
    """Existing health check endpoint."""

    def test_ping(self, client):
        response = client.get("/")
        assert response.status_code == 200
        assert response.json() == {"app": "payment-gateway-api"}
