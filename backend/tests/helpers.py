from datetime import date, timedelta

TODAY = date.today()


def days_from_today(days: int) -> str:
    return (TODAY + timedelta(days=days)).isoformat()


def add(client, path: str, **fields) -> int:
    response = client.post(f"/api/{path}", json=fields)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def find(client, path: str, id: int) -> dict:
    return next(row for row in client.get(f"/api/{path}").json() if row["id"] == id)


def deal_names_in(client, stage: str) -> list[str]:
    deals = [deal for deal in client.get("/api/deals").json() if deal["stage"] == stage]
    return [deal["name"] for deal in sorted(deals, key=lambda deal: deal["position"])]
