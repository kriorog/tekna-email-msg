from __future__ import annotations

import re
from typing import Dict, Optional


_MESSAGE_TYPE_MAP = {
    "W&B": ["W&B", "W/B", "WB", "WEIGHT AND BALANCE", "WEIGHT&BALANCE"],
    "LOADSHEET": ["LOADSHEET", "LOAD SHEET", "LOADSHEETS", "LDS"],
    "FINAL": ["FINAL", "FNL"],
    "AMENDED": ["AMENDED", "AMD", "AMEND", "UPDATED", "UPDATE"],
}


def _normalize_message_type(subject_upper: str) -> str:
    for normalized, variants in _MESSAGE_TYPE_MAP.items():
        for variant in variants:
            if variant in subject_upper:
                return normalized
    return "UNKNOWN"


def _find_flight_date(subject_upper: str) -> Optional[str]:
    match = re.search(r"\b(\d{4})[-/](\d{2})[-/](\d{2})\b", subject_upper)
    if match:
        return f"{match.group(1)}-{match.group(2)}-{match.group(3)}"
    match = re.search(r"\b(\d{4})(\d{2})(\d{2})\b", subject_upper)
    if match:
        return f"{match.group(1)}-{match.group(2)}-{match.group(3)}"
    return None


def _find_city_pair(subject_upper: str) -> tuple[Optional[str], Optional[str], Optional[str]]:
    match = re.search(r"\b([A-Z]{3})\s*[-/]\s*([A-Z]{3})\b", subject_upper)
    if match:
        dep = match.group(1)
        arr = match.group(2)
        return dep, arr, f"{dep}-{arr}"
    return None, None, None


def _find_flight_number(subject_upper: str) -> Optional[str]:
    match = re.search(r"\b([A-Z0-9]{2,3})\s?(\d{1,4}[A-Z]?)\b", subject_upper)
    if not match:
        return None
    airline = match.group(1)
    number = match.group(2)
    return f"{airline}{number}"


def parse_subject(subject: str) -> Dict[str, Optional[str]]:
    """
    Parse a subject line to extract flight identifiers.

    Examples:
        >>> parse_subject("BA220 2024-10-01 LHR-JFK FINAL")
        {'flight_date': '2024-10-01', 'flight_number': 'BA220', 'dep': 'LHR', 'arr': 'JFK',
         'city_pair': 'LHR-JFK', 'message_type': 'FINAL'}

        >>> parse_subject("W&B: AA 18 2024/11/07 DFW-LAX")
        {'flight_date': '2024-11-07', 'flight_number': 'AA18', 'dep': 'DFW', 'arr': 'LAX',
         'city_pair': 'DFW-LAX', 'message_type': 'W&B'}

        >>> parse_subject("LOADSHEET UA931 20241009 SFO/ORD")
        {'flight_date': '2024-10-09', 'flight_number': 'UA931', 'dep': 'SFO', 'arr': 'ORD',
         'city_pair': 'SFO-ORD', 'message_type': 'LOADSHEET'}

        >>> parse_subject("FYI: schedule change")
        {'flight_date': None, 'flight_number': None, 'dep': None, 'arr': None,
         'city_pair': None, 'message_type': 'UNKNOWN'}
    """
    subject_upper = subject.upper() if subject else ""

    flight_date = _find_flight_date(subject_upper)
    dep, arr, city_pair = _find_city_pair(subject_upper)
    flight_number = _find_flight_number(subject_upper)
    message_type = _normalize_message_type(subject_upper)

    return {
        "flight_date": flight_date,
        "flight_number": flight_number,
        "dep": dep,
        "arr": arr,
        "city_pair": city_pair,
        "message_type": message_type,
    }
