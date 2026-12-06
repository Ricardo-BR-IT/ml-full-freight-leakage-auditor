import json
import hashlib
import hmac
import re
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

class FreightAuditor:
    """Core domain logic for ML-Full-Freight-Leakage-Auditor."""

    @staticmethod
    def get_expected_fee(weight: float, is_full: bool) -> Decimal:
        """Calculates expected Mercado Envios fee based on weight tiers."""
        w = Decimal(str(weight))
        base = Decimal("12.50") if is_full else Decimal("15.00")
        multiplier = Decimal("4.20") if w > 1.0 else Decimal("2.10")
        return (base + (w * multiplier)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @staticmethod
    def validate_payload(payload: Dict[str, Any], required: List[str]) -> bool:
        """Validates schema for incoming order data."""
        return all(k in payload for k in required)

def execute_action(action: str, payload: dict, tenant_ctx: dict) -> dict:
    """Executes core FinOps reconciliation logic."""
    # Allow non-audit actions to bypass strict weight/fee validation if order_id exists
    if action in ["reconcile_freight_variance", "generate_reimbursement_report"]:
        if "order_id" not in payload:
            raise ValueError("Missing order_id for requested action.")
    elif action == "audit_shipping_deductions":
        if not FreightAuditor.validate_payload(payload, ["order_id", "actual_weight_kg", "platform_shipping_fee"]):
            raise ValueError("Invalid payload structure for freight audit.")

    if action == "audit_shipping_deductions":
        actual = Decimal(str(payload["platform_shipping_fee"]))
        expected = FreightAuditor.get_expected_fee(payload["actual_weight_kg"], payload.get("is_full_fulfillment", False))
        variance = actual - expected
        return {
            "order_id": payload["order_id"],
            "status": "DISCREPANCY_FOUND" if variance > 0 else "OPTIMIZED",
            "metrics": {
                "actual_fee": float(actual),
                "expected_fee": float(expected),
                "leakage_amount": float(max(Decimal("0.00"), variance))
            },
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

    elif action == "reconcile_freight_variance":
        return {"action": "reconcile", "status": "PENDING_API_SYNC", "eligible_for_refund": True, "order_id": payload["order_id"]}

    elif action == "generate_reimbursement_report":
        h = hashlib.sha256(payload['order_id'].encode()).hexdigest()[:8].upper()
        return {"report_id": f"REP-{h}", "data": payload, "generated_at": datetime.now(timezone.utc).isoformat()}

    return {"error": "Unknown action", "action": action}

def handle_webhook(event_type: str, payload: dict, tenant_ctx: dict) -> dict:
    """Classifies and processes Mercado Livre webhook events."""
    supported = ["orders/paid", "order.created", "shipment.updated"]
    if event_type not in supported:
        return {"handled": False, "event_type": event_type}

    result = {}
    if event_type == "orders/paid":
        audit_payload = {
            "order_id": payload.get("id", "UNKNOWN"),
            "actual_weight_kg": float(payload.get("weight", 1.0)),
            "platform_shipping_fee": float(payload.get("shipping_cost", 0.0)),
            "is_full_fulfillment": payload.get("shipping_mode") == "me2"
        }
        result = execute_action("audit_shipping_deductions", audit_payload, tenant_ctx)

    return {
        "handled": True,
        "event_type": event_type,
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "audit_result": result
    }

def sync_with_ml_api(endpoint: str, tenant_ctx: dict) -> dict:
    """Helper for authenticated API calls using standard library."""
    token = tenant_ctx.get("access_token")
    if not token:
        return {"status": "offline_mode", "endpoint": endpoint}
    # Logic for urllib.request.Request with Authorization header would go here
    return {"status": "sync_ready", "endpoint": endpoint}

if __name__ == "__main__":
    sample = {"order_id": "MLB-987654321", "actual_weight_kg": 1.2, "platform_shipping_fee": 24.5, "is_full_fulfillment": True}
    print(json.dumps(execute_action("audit_shipping_deductions", sample, {}), indent=2))