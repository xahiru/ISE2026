"""PostgreSQL integration tests for customer uploaded statement analysis."""

def login_alice(client):
    response = client.post("/api/auth/login", json={
        "email": "alice@example.com",
        "password": "Alice-FINN-Password-2026",
    })
    assert response.status_code == 200


def login_bob(client):
    response = client.post("/api/auth/login", json={
        "email": "bob@example.com",
        "password": "Bob-FINN-Password-2026",
    })
    assert response.status_code == 200


def upload_csv(client, filename, body):
    return client.post(
        "/api/billflow/import",
        files={"file": (filename, body.encode("utf-8"), "text/csv")},
    )


def test_statement_csv_import_analysis_and_report(client):
    login_alice(client)
    csv_body = (
        "date,description,amount,currency\n"
        "2026-01-01,Salary,3000.00,USD\n"
        "2026-01-03,Netflix subscription,-15.99,USD\n"
        "2026-02-03,Netflix subscription,-15.99,USD\n"
        "2026-03-03,Netflix subscription,-15.99,USD\n"
        "2026-03-05,Groceries,-120.50,USD\n"
    )
    uploaded = upload_csv(client, "statement.csv", csv_body)
    assert uploaded.status_code == 200
    result = uploaded.json()
    assert result["status"] == "imported"
    assert result["transaction_count"] == 5
    assert result["currency"] == "USD"
    code = result["bill_code"]

    bills = client.get("/api/billflow/bills")
    assert bills.status_code == 200
    assert bills.json()["total"] == 1
    assert bills.json()["items"][0]["bill_code"] == code

    detail = client.get(f"/api/billflow/bills/{code}")
    assert detail.status_code == 200
    analysis = detail.json()["analysis"]
    assert analysis["totals"]["income"] == 3000.0
    assert analysis["totals"]["spending"] == 168.47
    assert any(item["name"] == "Groceries" for item in analysis["categories"])
    assert analysis["recurring"]
    assert "Netflix" in analysis["recurring"][0]["name"]

    monthly_json = client.get(f"/api/billflow/bills/{code}/report?period=monthly&format=json")
    assert monthly_json.status_code == 200
    assert monthly_json.json()["totals"]["transaction_count"] == 2
    assert monthly_json.json()["date_from"] == "2026-03-01"

    csv_report = client.get(f"/api/billflow/bills/{code}/report?period=monthly&format=csv")
    assert csv_report.status_code == 200
    assert "text/csv" in csv_report.headers["content-type"]
    assert "Netflix subscription" in csv_report.text
    assert "Groceries" in csv_report.text
    assert len(csv_report.text.splitlines()) == 3


def test_exact_duplicate_statement_file_is_not_imported_twice(client):
    login_alice(client)
    content = "date,description,amount\n2026-01-01,Salary,1000.00\n"
    first = upload_csv(client, "one.csv", content)
    second = upload_csv(client, "renamed.csv", content)
    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["status"] == "duplicate_file"
    assert first.json()["bill_code"] == second.json()["bill_code"]
    transactions = client.get("/api/billflow/transactions")
    assert transactions.status_code == 200
    assert len(transactions.json()["transactions"]) == 1


def test_statement_is_private_to_the_uploading_customer(client):
    login_alice(client)
    uploaded = upload_csv(
        client,
        "private.csv",
        "date,description,amount\n2026-01-01,Private expense,-20.00\n",
    )
    code = uploaded.json()["bill_code"]
    client.post("/api/auth/logout")

    login_bob(client)
    assert client.get(f"/api/billflow/bills/{code}").status_code == 404
    assert client.get("/api/billflow/bills").json()["items"] == []
    assert client.get("/api/billflow/transactions").json()["transactions"] == []


def test_ambiguous_date_is_rejected_instead_of_guessed(client):
    login_alice(client)
    uploaded = upload_csv(
        client,
        "ambiguous.csv",
        "date,description,amount\n03/04/2026,Shop,-10.00\n",
    )
    assert uploaded.status_code == 422
    assert "Ambiguous date" in uploaded.json()["detail"]


def test_invalid_money_precision_is_rejected(client):
    login_alice(client)
    uploaded = upload_csv(
        client,
        "precision.csv",
        "date,description,amount\n2026-01-01,Shop,-10.999\n",
    )
    assert uploaded.status_code == 422
    assert "more than two decimal places" in uploaded.json()["detail"]


def test_statement_import_requires_authentication(client):
    response = upload_csv(
        client,
        "unsigned.csv",
        "date,description,amount\n2026-01-01,Shop,-10.00\n",
    )
    assert response.status_code == 401


def test_unsupported_statement_file_type_is_rejected(client):
    login_alice(client)
    response = client.post(
        "/api/billflow/import",
        files={"file": ("statement.pdf", b"%PDF not parsed", "application/pdf")},
    )
    assert response.status_code == 415


def test_debit_and_credit_columns_are_normalized(client):
    login_alice(client)
    uploaded = upload_csv(
        client,
        "debit-credit.csv",
        "date,description,debit,credit,currency\n"
        "2026-01-01,Groceries,50.00,,CNY\n"
        "2026-01-02,Salary,,1000.00,CNY\n",
    )
    assert uploaded.status_code == 200
    rows = client.get("/api/billflow/transactions").json()["transactions"]
    amounts = {row["description"]: row["amount"] for row in rows}
    assert amounts["Groceries"] == -50.0
    assert amounts["Salary"] == 1000.0


def test_default_currency_is_disclosed_as_an_assumption(client):
    login_alice(client)
    uploaded = upload_csv(
        client,
        "no-currency.csv",
        "date,description,amount\n2026-01-01,Groceries,-25.00\n",
    )
    assert uploaded.status_code == 200
    result = uploaded.json()
    assert result["currency"] == "CNY"
    assert result["currency_inferred"] is True
    assert "confidence" not in result
    assert result["audit"]["currency"]["inferred"] is True
    checks = {item["name"]: item for item in result["audit"]["integrity"]["checks"]}
    assert checks["currency_consistency"]["status"] == "warn"
    assert result["audit"]["integrity"]["verdict"] == "review"


def test_explicit_currency_is_not_marked_as_inferred(client):
    login_alice(client)
    uploaded = upload_csv(
        client,
        "explicit-currency.csv",
        "date,description,amount,currency\n2026-01-01,Salary,1200.00,USD\n",
    )
    assert uploaded.status_code == 200
    result = uploaded.json()
    assert result["currency"] == "USD"
    assert result["currency_inferred"] is False
    assert "confidence" not in result
    assert result["audit"]["currency"]["inferred"] is False
    checks = {item["name"]: item for item in result["audit"]["integrity"]["checks"]}
    assert checks["currency_consistency"]["status"] == "pass"


def test_mixed_currency_aggregates_require_explicit_currency(client):
    login_alice(client)
    cny = upload_csv(
        client,
        "cny.csv",
        "date,description,amount,currency\n2026-01-01,Groceries,-100.00,CNY\n",
    )
    usd = upload_csv(
        client,
        "usd.csv",
        "date,description,amount,currency\n2026-01-02,Groceries,-20.00,USD\n",
    )
    assert cny.status_code == 200
    assert usd.status_code == 200

    assert client.get("/api/billflow/summary").status_code == 409
    assert client.get("/api/billflow/overview").status_code == 409

    cny_summary = client.get("/api/billflow/summary?currency=CNY")
    usd_overview = client.get("/api/billflow/overview?currency=USD")
    assert cny_summary.status_code == 200
    assert usd_overview.status_code == 200
    assert cny_summary.json()["totals"]["spending"] == 100.0
    assert usd_overview.json()["spending"] == 20.0
    assert cny_summary.json()["currency"] == "CNY"
    assert usd_overview.json()["currency"] == "USD"
