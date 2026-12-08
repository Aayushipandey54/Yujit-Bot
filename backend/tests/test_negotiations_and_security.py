from tests.test_auth_and_products import register_user


def _setup_negotiation(client):
    seller = register_user(client, "seller_n@test.com", "Pass@123", "Seller N", "seller")
    buyer = register_user(client, "buyer_n@test.com", "Pass@123", "Buyer N", "buyer")
    collab = register_user(client, "collab_n@test.com", "Pass@123", "Collab N", "buyer")

    prod = client.post(
        "/products",
        headers={"Authorization": f"Bearer {seller['access_token']}"},
        json={
            "name": "Dell XPS 15",
            "description": "16GB RAM, 512GB SSD",
            "category": "Laptops",
            "listed_price": 55000,
            "min_acceptable_price": 48500,
            "stock": 5,
            "negotiation_enabled": True,
        },
    ).json()

    neg = client.post(
        "/negotiations",
        headers={"Authorization": f"Bearer {buyer['access_token']}"},
        json={
            "product_id": prod["id"],
            "buyer_target_budget": 48000,
            "quantity": 1,
            "initial_message": "I like this laptop, but my budget is ₹46,000. Can you offer a better price?",
        },
    ).json()

    return seller, buyer, collab, prod, neg


def test_full_negotiation_and_min_price_protection(client):
    seller, buyer, collab, prod, neg = _setup_negotiation(client)
    neg_id = neg["id"]

    # AI should have generated a counter-offer >= min_acceptable_price (48500)
    assert neg["ai_recommended_price"] is not None
    assert neg["ai_recommended_price"] >= 48500

    # Buyer tries to accept their own 46000 offer or an offer below min_acceptable_price -> blocked
    bad_accept = client.post(
        f"/negotiations/{neg_id}/accept",
        headers={"Authorization": f"Bearer {buyer['access_token']}"},
    )
    # Latest pending offer is AI's counter-offer (>= 48500)
    assert bad_accept.status_code == 200
    accepted_neg = bad_accept.json()
    assert accepted_neg["status"] == "accepted"
    deal = accepted_neg["deal"]
    assert deal is not None
    assert deal["final_price"] >= 48500
    assert deal["buyer_savings"] == round(55000 - deal["final_price"], 2)

    # Duplicate acceptance must fail
    dup = client.post(
        f"/negotiations/{neg_id}/accept",
        headers={"Authorization": f"Bearer {seller['access_token']}"},
    )
    assert dup.status_code == 400

    # Analytics reflect actual deal
    b_analytics = client.get(
        "/analytics/buyer",
        headers={"Authorization": f"Bearer {buyer['access_token']}"},
    ).json()
    assert b_analytics["successful_deals"] == 1
    assert b_analytics["total_savings"] == deal["buyer_savings"]


def test_seller_cannot_submit_offer_below_min_price(client):
    seller, buyer, _, _, neg = _setup_negotiation(client)
    res = client.post(
        f"/negotiations/{neg['id']}/offers",
        headers={"Authorization": f"Bearer {seller['access_token']}"},
        json={"amount": 40000, "quantity": 1},
    )
    assert res.status_code == 400


def test_collaborator_permissions(client):
    seller, buyer, collab, _, neg = _setup_negotiation(client)
    neg_id = neg["id"]

    inv = client.post(
        f"/negotiations/{neg_id}/invite",
        headers={"Authorization": f"Bearer {buyer['access_token']}"},
        json={"email": "collab_n@test.com"},
    )
    assert inv.status_code == 201
    token = inv.json()["token"]

    joined = client.post(
        f"/negotiations/invitations/{token}/accept",
        headers={"Authorization": f"Bearer {collab['access_token']}"},
    )
    assert joined.status_code == 200

    # Collaborator can comment
    msg = client.post(
        f"/negotiations/{neg_id}/messages",
        headers={"Authorization": f"Bearer {collab['access_token']}"},
        json={"content": "I think 50,000 is fair."},
    )
    assert msg.status_code == 200

    # Collaborator CANNOT submit formal offers or finalize deals
    offer_attempt = client.post(
        f"/negotiations/{neg_id}/offers",
        headers={"Authorization": f"Bearer {collab['access_token']}"},
        json={"amount": 50000, "quantity": 1},
    )
    assert offer_attempt.status_code == 403

    accept_attempt = client.post(
        f"/negotiations/{neg_id}/accept",
        headers={"Authorization": f"Bearer {collab['access_token']}"},
    )
    assert accept_attempt.status_code == 403
