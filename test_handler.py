import pytest
from decimal import Decimal
from handler import execute_action, handle_webhook

def test_audit_shipping_deductions_logic():
    """Verify exact numeric invariants for freight leakage calculation."""
    payload = {
        "order_id": "MLB-987654321",
        "actual_weight_kg": 1.2,
        "platform_shipping_fee": 24.5,
        "is_full_fulfillment": True
    }
    # Expected: Base 12.50 + (1.2 * 4.20) = 12.50 + 5.04 = 17.54
    result = execute_action("audit_shipping_deductions", payload, {})
    
    assert result["order_id"] == "MLB-987654321"
    assert result["status"] == "DISCREPANCY_FOUND"
    assert result["metrics"]["expected_fee"] == 17.54
    assert result["metrics"]["actual_fee"] == 24.5
    assert result["metrics"]["leakage_amount"] == 6.96

def test_secondary_actions_edge_cases():
    """Test reconciliation and report generation with B2B edge cases."""
    # Test reconcile_freight_variance
    recon_payload = {"order_id": "B2B-123"}
    recon = execute_action("reconcile_freight_variance", recon_payload, {})
    assert recon["status"] == "PENDING_API_SYNC"
    assert recon["eligible_for_refund"] is True

    # Test generate_reimbursement_report
    report = execute_action("generate_reimbursement_report", {"order_id": "B2B-999"}, {})
    assert "report_id" in report
    assert report["report_id"].startswith("REP-")
    assert len(report["report_id"]) == 12  # REP- + 8 chars

def test_handle_webhook_integration():
    """Verify webhook classification and processing flow."""
    webhook_payload = {
        "id": "MLB-555",
        "weight": 0.5,
        "shipping_cost": 5.0,
        "shipping_mode": "me2"
    }
    result = handle_webhook("orders/paid", webhook_payload, {})
    
    assert result["handled"] is True
    assert result["event_type"] == "orders/paid"
    assert result["audit_result"]["order_id"] == "MLB-555"
    assert "processed_at" in result

def test_boundary_and_invalid_inputs():
    """Test resilience against missing keys and invalid actions."""
    # Test missing required fields for audit
    with pytest.raises(ValueError, match="Invalid payload structure"):
        execute_action("audit_shipping_deductions", {"order_id": "123"}, {})

    # Test unknown action
    unknown = execute_action("unknown_action", {}, {})
    assert unknown["error"] == "Unknown action"

    # Test zero weight boundary
    zero_weight = {
        "order_id": "ZERO-001",
        "actual_weight_kg": 0.0,
        "platform_shipping_fee": 10.0,
        "is_full_fulfillment": False
    }
    # Expected: Base 15.00 + (0.0 * 2.10) = 15.00
    res = execute_action("audit_shipping_deductions", zero_weight, {})
    assert res["metrics"]["expected_fee"] == 15.00
    assert res["status"] == "OPTIMIZED"

def test_webhook_unsupported_event():
    """Verify unsupported events return handled False."""
    result = handle_webhook("shipment.cancelled", {}, {})
    assert result["handled"] is False
    assert result["event_type"] == "shipment.cancelled"

def test_reconcile_missing_order_id():
    """Verify ValueError on missing order_id for reconciliation."""
    with pytest.raises(ValueError, match="Missing order_id"):
        execute_action("reconcile_freight_variance", {}, {})