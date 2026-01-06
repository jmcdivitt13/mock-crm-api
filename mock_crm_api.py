from fastapi import FastAPI, Header, HTTPException
from datetime import datetime, timezone
from typing import Optional, Dict, Set, Any

app = FastAPI(title="Mock CRM API", version="1.0.0")

API_KEY_TO_CLIENTS: Dict[str, Set[str]] = {
    "staging-key-internal": {"1001", "2002"},
}

MOCK: Dict[str, Any] = {
    "1001": {
        "client_display_name": "Client 1001",
        "settlements": [
            {
                "settlement_id": "S-1001-01",
                "creditor_name": "Capital One",
                "original_balance": 8200.00,
                "settled_amount": 4100.00,
                "accepted_date": "2025-09-12",
                "status": "in_payment",
                "payment_terms": {
                    "payments_total": 6,
                    "payments_completed": 2,
                    "payment_frequency": "monthly",
                    "payment_amount": 683.33,
                    "next_payment_date": "2026-01-20",
                },
            },
            {
                "settlement_id": "S-1001-02",
                "creditor_name": "Chase",
                "original_balance": 5600.00,
                "status": "in_negotiation",
                "settled_amount": None,
                "accepted_date": None,
                "payment_terms": None,
            },
        ],
        "schedule": [
            {
                "settlement_id": "S-1001-01",
                "creditor_name": "Capital One",
                "due_date": "2026-01-20",
                "amount_due": 683.33,
                "status": "scheduled",
            }
        ],
    },
    "2002": {
        "client_display_name": "Client 2002",
        "settlements": [],
        "schedule": [],
    },
}

def require_auth(authorization: Optional[str], client_id: str) -> None:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing Authorization header")
    token = authorization.split(" ", 1)[1].strip()
    allowed = API_KEY_TO_CLIENTS.get(token)
    if not allowed or client_id not in allowed:
        raise HTTPException(status_code=403, detail="Forbidden")

@app.get("/v1/clients/{client_id}/summary")
def get_summary(client_id: str, authorization: Optional[str] = Header(default=None)):
    require_auth(authorization, client_id)
    if client_id not in MOCK:
        raise HTTPException(status_code=404, detail="Unknown client_id")

    settlements = MOCK[client_id]["settlements"]
    counts = {"pending": 0, "in_negotiation": 0, "in_payment": 0, "completed": 0}
    for s in settlements:
        counts[s["status"]] += 1

    return {
        "client_id": client_id,
        "client_display_name": MOCK[client_id]["client_display_name"],
        "last_updated_utc": datetime.now(timezone.utc).isoformat(),
        "totals": {
            "total_accounts": len(settlements),
            "accounts_completed": counts["completed"],
            "accounts_in_payment": counts["in_payment"],
            "accounts_pending": counts["pending"] + counts["in_negotiation"],
        },
    }

@app.get("/v1/clients/{client_id}/settlements")
def list_settlements(
    client_id: str,
    status: Optional[str] = None,
    authorization: Optional[str] = Header(default=None),
):
    require_auth(authorization, client_id)
    if client_id not in MOCK:
        raise HTTPException(status_code=404, detail="Unknown client_id")

    settlements = MOCK[client_id]["settlements"]
    if status:
        settlements = [s for s in settlements if s.get("status") == status]

    return {"client_id": client_id, "settlements": settlements}

@app.get("/v1/clients/{client_id}/payment-schedule")
def get_schedule(client_id: str, authorization: Optional[str] = Header(default=None)):
    require_auth(authorization, client_id)
    if client_id not in MOCK:
        raise HTTPException(status_code=404, detail="Unknown client_id")

    return {"client_id": client_id, "items": MOCK[client_id]["schedule"]}

