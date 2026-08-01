import os
import json
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
CASES_FILE = os.path.join(DATA_DIR, "cases.json")
os.makedirs(DATA_DIR, exist_ok=True)

def _load_cases() -> Dict[str, Any]:
    if not os.path.exists(CASES_FILE):
        return {}
    try:
        with open(CASES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def _save_cases(cases: Dict[str, Any]):
    with open(CASES_FILE, "w", encoding="utf-8") as f:
        json.dump(cases, f, indent=2)

def create_case(
    model: str = "Dell Inspiron 15 3552",
    manufacturer: str = "Dell",
    symptoms: Optional[List[str]] = None,
    context_flags: Optional[Dict[str, bool]] = None
) -> Dict[str, Any]:
    """Creates a new persistent Laptop Diagnostic Case."""
    cases = _load_cases()
    
    count = len(cases) + 1
    case_id = f"AF-2026-{count:05d}"
    now_iso = datetime.utcnow().isoformat() + "Z"

    # Default initial verification status
    verification_status = "VERIFIED" if "Dell" in model or "Apple" in model or "HP" in model or "Lenovo" in model else "UNVERIFIED"

    case_data = {
        "case_id": case_id,
        "timestamp": now_iso,
        "last_updated": now_iso,
        "diagnostic_state": "IDENTIFYING_DEVICE",
        "device_info": {
            "manufacturer": manufacturer,
            "model": model,
            "verification_status": verification_status,
            "board_id": "Unknown Board",
            "bios_version": "Unknown BIOS"
        },
        "symptoms": symptoms or ["Laptop won't power on"],
        "context_flags": context_flags or {
            "dropped": False,
            "liquid_damage": False,
            "charger_replaced": False,
            "bios_updated": False
        },
        "measurements": [
            {"test_point": "DC_IN Jack", "expected": "19.5V", "actual": "Not measured", "unit": "V", "result": "NOT_MEASURED"},
            {"test_point": "+B Main Rail", "expected": "19.5V", "actual": "Not measured", "unit": "V", "result": "NOT_MEASURED"},
            {"test_point": "+3VALW Rail", "expected": "3.3V", "actual": "Not measured", "unit": "V", "result": "NOT_MEASURED"},
            {"test_point": "+5VALW Rail", "expected": "5.0V", "actual": "Not measured", "unit": "V", "result": "NOT_MEASURED"}
        ],
        "evidence_ledger": [],
        "vision_insights": "",
        "diagnosis": "Awaiting diagnostic evidence & technician measurement inputs.",
        "confidence_level": "PENDING",
        "repair_procedure": [],
        "verification_checklist": [
            {"item": "DC Input Voltage Verified", "status": "PENDING"},
            {"item": "+B Main Power Rail Verified", "status": "PENDING"},
            {"item": "System Boot & Display Verification", "status": "PENDING"},
            {"item": "Battery Charging Verification", "status": "PENDING"}
        ],
        "technician_notes": [],
        "timeline": [
            {"timestamp": now_iso, "event": f"Diagnostic Case {case_id} initialized for {model}"}
        ]
    }

    cases[case_id] = case_data
    _save_cases(cases)
    return case_data

def get_case(case_id: str) -> Optional[Dict[str, Any]]:
    cases = _load_cases()
    return cases.get(case_id)

def list_all_cases() -> List[Dict[str, Any]]:
    cases = _load_cases()
    return list(cases.values())

def add_measurement(
    case_id: str,
    test_point: str,
    expected: str,
    actual: str,
    unit: str = "V"
) -> Optional[Dict[str, Any]]:
    """Adds or updates a technician measurement for a case."""
    cases = _load_cases()
    case = cases.get(case_id)
    if not case:
        return None

    # Calculate PASS / FAIL result
    result = "NOT_MEASURED"
    if actual and actual.lower() != "not measured":
        try:
            # Simple numeric comparison heuristic
            exp_num = float(''.join(c for c in expected if c.isdigit() or c == '.'))
            act_num = float(''.join(c for c in actual if c.isdigit() or c == '.'))
            diff = abs(exp_num - act_num)
            result = "PASS" if diff <= (exp_num * 0.15) else "FAIL"
        except Exception:
            result = "PASS" if actual.strip() != "0V" else "FAIL"

    now_iso = datetime.utcnow().isoformat() + "Z"
    
    # Update existing measurement or add new
    existing = False
    for m in case["measurements"]:
        if m["test_point"].lower() == test_point.lower():
            m["expected"] = expected
            m["actual"] = actual
            m["unit"] = unit
            m["result"] = result
            existing = True
            break

    if not existing:
        case["measurements"].append({
            "test_point": test_point,
            "expected": expected,
            "actual": actual,
            "unit": unit,
            "result": result
        })

    # Record evidence
    case["evidence_ledger"].append({
        "type": "TECHNICIAN MEASUREMENT",
        "desc": f"{test_point}: Measured {actual} (Expected {expected}) -> {result}",
        "timestamp": now_iso
    })

    case["timeline"].append({
        "timestamp": now_iso,
        "event": f"Logged Measurement: {test_point} = {actual} ({result})"
    })
    
    case["diagnostic_state"] = "AWAITING_MEASUREMENT"
    case["last_updated"] = now_iso
    cases[case_id] = case
    _save_cases(cases)
    return case

def add_technician_note(case_id: str, note_text: str) -> Optional[Dict[str, Any]]:
    cases = _load_cases()
    case = cases.get(case_id)
    if not case:
        return None

    now_iso = datetime.utcnow().isoformat() + "Z"
    case["technician_notes"].append({
        "timestamp": now_iso,
        "note": note_text
    })
    case["timeline"].append({
        "timestamp": now_iso,
        "event": f"Note added: {note_text[:50]}..."
    })
    case["last_updated"] = now_iso
    cases[case_id] = case
    _save_cases(cases)
    return case

def update_case_diagnosis(
    case_id: str,
    diagnosis: str,
    confidence: str,
    repair_procedure: List[str],
    state: str = "DIAGNOSIS_READY"
) -> Optional[Dict[str, Any]]:
    cases = _load_cases()
    case = cases.get(case_id)
    if not case:
        return None

    now_iso = datetime.utcnow().isoformat() + "Z"
    case["diagnosis"] = diagnosis
    case["confidence_level"] = confidence
    case["repair_procedure"] = repair_procedure
    case["diagnostic_state"] = state
    case["last_updated"] = now_iso
    case["timeline"].append({
        "timestamp": now_iso,
        "event": f"Diagnosis generated: {diagnosis[:60]}... (Confidence: {confidence})"
    })
    cases[case_id] = case
    _save_cases(cases)
    return case
