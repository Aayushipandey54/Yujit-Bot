def register_user(client, email, password, full_name, role="buyer"):
    res = client.post(
        "/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": full_name,
            "role": role,
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_auth_register_login_and_profile(client):
    reg = register_user(client, "buyer1@test.com", "Secret@123", "Buyer One", "buyer")
    token = reg["access_token"]
    assert reg["user"]["role"] == "buyer"

    login = client.post(
        "/auth/login",
        json={"email": "buyer1@test.com", "password": "Secret@123"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["email"] == "buyer1@test.com"

    prof = client.post(
        "/auth/profile",
        headers={"Authorization": f"Bearer {token}"},
        json={"target_budget": 45000, "default_strategy": "cooperative"},
    )
    assert prof.status_code == 200
    assert prof.json()["target_budget"] == 45000
    assert prof.json()["default_strategy"] == "cooperative"


def test_buyer_cannot_create_product_and_min_price_is_hidden(client):
    buyer = register_user(client, "b@test.com", "Pass@123", "Buyer B", "buyer")
    seller = register_user(client, "s@test.com", "Pass@123", "Seller S", "seller")
    other_seller = register_user(client, "s2@test.com", "Pass@123", "Seller Two", "seller")

    # Buyer blocked from creating product
    res = client.post(
        "/products",
        headers={"Authorization": f"Bearer {buyer['access_token']}"},
        json={
            "name": "Dell Laptop",
            "description": "High performance laptop",
            "category": "Laptops",
            "listed_price": 55000,
            "min_acceptable_price": 48000,
            "stock": 5,
        },
    )
    assert res.status_code == 403

    # Seller creates product
    created = client.post(
        "/products",
        headers={"Authorization": f"Bearer {seller['access_token']}"},
        json={
            "name": "Dell Laptop",
            "description": "High performance laptop",
            "category": "Laptops",
            "listed_price": 55000,
            "min_acceptable_price": 48000,
            "stock": 5,
        },
    )
    assert created.status_code == 201
    prod = created.json()
    assert prod["min_acceptable_price"] == 48000
    pid = prod["id"]

    # Public list MUST NOT include min_acceptable_price
    public_list = client.get("/products").json()
    assert len(public_list) == 1
    assert "min_acceptable_price" not in public_list[0]

    # Buyer detail MUST NOT include min_acceptable_price
    buyer_detail = client.get(
        f"/products/{pid}",
        headers={"Authorization": f"Bearer {buyer['access_token']}"},
    ).json()
    assert "min_acceptable_price" not in buyer_detail

    # Owning seller detail DOES include min_acceptable_price
    seller_detail = client.get(
        f"/products/{pid}",
        headers={"Authorization": f"Bearer {seller['access_token']}"},
    ).json()
    assert seller_detail["min_acceptable_price"] == 48000

    # Other seller cannot update or delete
    upd = client.put(
        f"/products/{pid}",
        headers={"Authorization": f"Bearer {other_seller['access_token']}"},
        json={"listed_price": 52000},
    )
    assert upd.status_code == 403
