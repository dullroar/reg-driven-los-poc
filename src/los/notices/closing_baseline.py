"""Find the most recent delivered Loan Estimate for a Closing Disclosure."""

import hashlib
import json
from datetime import datetime

from los.errors import FactError


def select_closing_disclosure_baseline(rows, events, request_id, as_of):
    """Return the original communication and snapshot, with verified send evidence."""
    candidates = []
    for row in rows:
        try:
            sent = datetime.fromisoformat(row["sent_at"])
            if sent.tzinfo is None or as_of.tzinfo is None:
                raise ValueError("time zone missing")
            if sent > as_of:
                continue
            snapshot = json.loads(row["data_snapshot"])
            scope = snapshot.get("credit_request_id")
            if not scope:
                raise FactError("Loan Estimate scope needs review before the Closing Disclosure.")
            if scope != request_id:
                continue
            matches = [
                e
                for e in events
                if isinstance(e.payload.get("communication_ids"), list)
                and row["communication_id"] in e.payload["communication_ids"]
                and e.occurred_at == sent
                and e.recorded_at <= as_of
                and e.payload.get("notice_id") == "N-08-LE"
                and e.payload.get("method") == row["method"]
            ]
            if (
                row["method"] not in {"in_person", "us_mail", "courier", "electronic"}
                or hashlib.sha256(row["content"].encode()).hexdigest() != row["content_sha256"]
                or len(matches) != 1
            ):
                raise FactError("Loan Estimate delivery evidence needs review before the Closing Disclosure.")
            if not isinstance(snapshot.get("cash_to_close"), dict) or not isinstance(
                snapshot.get("cash_to_close_display"), dict
            ):
                raise FactError("Loan Estimate exact cash to close evidence needs review.")
            candidates.append((sent, row["communication_id"], row, snapshot))
        except (TypeError, ValueError, AttributeError, KeyError) as exc:
            raise FactError("Loan Estimate delivery evidence needs review before the Closing Disclosure.") from exc
    if not candidates:
        raise FactError("A delivered Loan Estimate for this credit request is required.")
    latest = max(item[0] for item in candidates)
    if sum(item[0] == latest for item in candidates) != 1:
        raise FactError("The order of delivered Loan Estimates needs review.")
    _, _, row, snapshot = next(item for item in candidates if item[0] == latest)
    return row, snapshot
